"""Portable evaluation guard derived from Phase 3D-A; owned workers only.

No application GPU settings are changed. Missing activity/job readings fail closed.
"""
from pathlib import Path
from copy import deepcopy
import json,time,math,threading,subprocess,sqlite3,psutil
R=Path(__file__).parent
from app.infrastructure.config import DATABASE_PATH
from dataclasses import asdict
from . import preload_policy as budgets
_OFFLINE_CAPABILITY=object()
DB=DATABASE_PATH.resolve()
RAM_FLOOR=2*2**30;VRAM_FLOOR=512;ACTIVITY_EPSILON=.1;SUSTAINED=2;QUIET=5;STALE=3

def measured_activity(record,expected,now):
 """A complete valid engine inventory can report no context for an idle PID.

 Missing/stale/invalid global telemetry is never interpreted as zero activity.
 Process creation identities and job state are independently monitored below.
 """
 if (not isinstance(record.get('time'),(int,float)) or isinstance(record.get('time'),bool) or not math.isfinite(record['time'])
     or record.get('version')!='gpu-engine-activity-1.1.0' or record.get('global_valid') is not True
     or type(record.get('global_counter_count')) is not int or record['global_counter_count']<=0
     or abs(now-record.get('time',0))>=STALE or set(record.get('requested_ids',()))!=expected):return False,0
 samples=record.get('samples',[])
 if isinstance(samples,dict):samples=[samples]
 seen={int(s['instance'].split('_')[1]) for s in samples}
 observed=set(record.get('observed_gpu_pids',()))
 if (not seen<=expected or not seen<=observed or expected & observed != seen
     or record.get('counter_count')!=len(samples)
     or not all(s['status'] in (0,1) and math.isfinite(s['percent']) and s['percent']>=0 for s in samples)):return False,0
 return True,max((s['percent'] for s in samples),default=0)

def diagnostic_copy(value):
 """Keep invalid numeric telemetry explicit and safely persistable, never zero."""
 if isinstance(value,float) and not math.isfinite(value):return {'invalid_nonfinite_number':repr(value)}
 if isinstance(value,dict):return {k:diagnostic_copy(v) for k,v in value.items()}
 if isinstance(value,(list,tuple)):return [diagnostic_copy(v) for v in value]
 return deepcopy(value)

class Policy:
 def __init__(self):self.quiet=0;self.active=0
 def activity(self,valid,pct):
  if not valid:return 'GPU activity measurement invalid or missing'
  if pct>ACTIVITY_EPSILON:
   self.active+=1;self.quiet=0
   if self.active>=SUSTAINED:return 'Sustained backend GPU-engine activity detected'
  else:self.active=0;self.quiet+=1
  return None
 @staticmethod
 def resources(ram,free):
  if ram<RAM_FLOOR:return 'Available RAM below2GiB'
  if free is not None and free<VRAM_FLOOR:return 'Free VRAM below512MiB'
 @staticmethod
 def jobs(counts):return 'Active Student1 processing/VTON job' if any(counts.values()) else None

def discover_backend(pid=None):
 p=psutil.Process(pid if pid is not None else __import__('os').getpid())
 children=p.children(recursive=True)
 return {'pid':p.pid,'created':p.create_time(),'exe':p.exe(),'children':{str(x.pid):x.create_time() for x in children}}

def job_counts():
 with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=.5) as c:
  return {t:c.execute('SELECT COUNT(*) FROM '+t+" WHERE status NOT IN ('completed','failed','cancelled','review_required'"+(",'draft'" if t=='group_visualisations' else '')+")").fetchone()[0] for t in ['processing_jobs','visualisations','group_visualisations']}

class Guard:
 def __init__(self,folder,identity,monitor_job=None,*,preload_policy=None,_offline_capability=None,additional_activity=None):
  if preload_policy is None:preload_policy=budgets.PRODUCTION
  if type(preload_policy) is not budgets.PreloadPolicy:raise ValueError('Invalid preload policy')
  if (not all(budgets.number(getattr(preload_policy,k)) for k in ('ram_gib','commit_gib','max_ram_drop_gib'))
      or type(preload_policy.free_vram_mib) is not int or type(preload_policy.stability_seconds) is not int):
   raise ValueError('Invalid preload policy values')
  if preload_policy!=budgets.PRODUCTION:
   budgets.validate_offline(preload_policy)
   if _offline_capability is not _OFFLINE_CAPABILITY:raise PermissionError('Offline policy cannot be selected by the production Guard constructor')
  self.preload_policy=preload_policy
  self.desktop_experiment=None  # Never selected by production/environment/preload policy.
  self.additional_activity=dict(additional_activity or {})
  self.activity_history=[];self.job_history=[]
  self.monitor_job=monitor_job
  self.folder=folder;self.identity=identity;self.proc=None;self.gpu=None;self.activity_proc=None;self.stop=threading.Event();self.unsafe=None;self.policy=Policy();self.gpu_last=None;self.activity_last=None;self.jobs_last=None;self.free_gpu=None;self.started=time.monotonic();self.lock=threading.RLock();self.threads=[]
 @classmethod
 def for_offline_qwen35(cls,folder,identity,*,preload_policy,approval,case,candidate_sha,monitor_job=None):
  budgets.validate_offline_approval(preload_policy,approval,case,candidate_sha)
  return cls(folder,identity,monitor_job,preload_policy=preload_policy,_offline_capability=_OFFLINE_CAPABILITY)
 @classmethod
 def for_student1_desktop(cls,folder,identity,session,*,monitor_job,additional_activity):
  from app.development.student1_desktop_experiment import RunSession
  if type(session) is not RunSession:raise PermissionError('Sealed Student 1 research session required')
  session.verify_gate(identity)
  additional_activity=session.activity_identities(identity,additional_activity)
  result=cls(folder,identity,monitor_job,additional_activity=additional_activity)
  result.desktop_experiment=session;session.attach(result)
  return result
 @classmethod
 def for_student1_review(cls,folder,identity,session,*,monitor_job,additional_activity):
  from .student1_review_execution import ReviewRun
  if type(session) is not ReviewRun:raise PermissionError('Server-scoped review execution required')
  session.verify_gate(identity)
  result=cls(folder,identity,monitor_job,additional_activity=session.activity_identities(identity,additional_activity))
  result.desktop_experiment=session;session.attach(result)
  return result
 def abort(self,reason):
  with self.lock:
   if self.unsafe is None:
    self.unsafe={'reason':reason,'time':time.time(),'owned_pid':None if self.proc is None else self.proc.pid,
      'activity_at_stop':deepcopy(self.activity_history[-SUSTAINED:]),'jobs_at_stop':deepcopy(self.job_history[-1:]),
      'helpers_at_stop':self.helper_status()}
    if self.proc is not None and self.proc.poll() is None:self.proc.terminate()
    try:(self.folder/'SAFETY_STOP.json').write_text(json.dumps(self.unsafe,indent=2))
    except OSError:pass  # Safety termination must not depend on writable logs.
 def attach(self,proc):
  with self.lock:
   self.proc=proc
   if self.unsafe is not None and proc.poll() is None:proc.terminate()
 def helper_status(self):
  """Private snapshot before cleanup; an exit code is not an inferred cause."""
  rows={}
  for name,process in [('gpu_memory',self.gpu),('gpu_activity',self.activity_proc)]:
   if process is not None:
    try:rows[name]=dict(pid=process.pid,exit_code=process.poll())
    except Exception:rows[name]=dict(identity_or_exit_unavailable=True)
  return rows
 def diagnostics(self):
  """Bounded private evidence survives removal of the temporary worker folder.

  Engine labels establish resource activity, not that a process ran a model.
  No admission decision or threshold is changed by these diagnostic records.
  """
  return diagnostic_copy(dict(backend_identity=self.identity,external_gpu_contexts=self.additional_activity,
    thresholds=dict(activity_percent=ACTIVITY_EPSILON,sustained_intervals=SUSTAINED,quiet_intervals=QUIET,stale_seconds=STALE,
      preload_ram_gib=self.preload_policy.ram_gib,runtime_ram_bytes=RAM_FLOOR,runtime_free_vram_mib=VRAM_FLOOR),
    activity=self.activity_history,jobs=self.job_history,safety_stop=self.unsafe,
    activity_helper_stderr_tail=getattr(self,'activity_stderr_tail','')))
 def observe_activity(self,record,now=None):
  now=time.time() if now is None else now
  expected={self.identity['pid'],*[int(p) for p in self.identity['children']],*self.additional_activity}
  valid,pct=measured_activity(record,expected,now)
  samples=record.get('samples',[])
  if isinstance(samples,dict):samples=[samples]
  detail=[]
  for sample in samples[:512]:
   instance=sample.get('instance','');parts=instance.split('_');pid=int(parts[1]) if len(parts)>1 and parts[1].isdigit() else None
   scope='backend' if pid==self.identity['pid'] else 'backend_child' if str(pid) in self.identity['children'] else 'external' if pid in self.additional_activity else 'unknown'
   detail.append(dict(instance=instance,pid=pid,scope=scope,engine_type=instance.split('_engtype_',1)[-1] if '_engtype_' in instance else 'unknown',
     percent=sample.get('percent'),status=sample.get('status')))
  reason=self.policy.activity(valid,pct)
  original_reason=reason
  if self.desktop_experiment is not None:
   reason=self.desktop_experiment.activity(self,record,valid)
  self.activity_history.append(dict(sample_time=record.get('time'),received_at=now,valid=valid,peak_percent=pct,
    global_valid=record.get('global_valid'),global_counter_count=record.get('global_counter_count'),requested_ids=record.get('requested_ids'),
    observed_gpu_pids=record.get('observed_gpu_pids'),counter_count=record.get('counter_count'),samples=detail,
    diagnostic_samples_truncated=len(samples)>512,quiet_intervals=self.policy.quiet,active_intervals=self.policy.active))
  if self.desktop_experiment is not None:
   self.activity_history[-1].update(experimental_policy=self.desktop_experiment.VERSION,
       valid_intervals=self.desktop_experiment.valid_intervals,original_policy_reason=original_reason,
       original_policy_would_admit=self.policy.quiet>=QUIET and original_reason is None)
  self.activity_history=self.activity_history[-6:];self.activity_last=time.monotonic()
  if reason:
   if reason==original_reason and valid and self.additional_activity and self.policy.active>=SUSTAINED:
    scopes={s['scope'] for r in self.activity_history[-SUSTAINED:] for s in r['samples'] if s['percent']>ACTIVITY_EPSILON}
    scope='external' if scopes=={'external'} else 'backend' if scopes<={'backend','backend_child'} else 'backend/external'
    reason='Sustained '+scope+' GPU-engine activity detected; engine activity does not establish model inference'
   self.abort(reason)
 def verify_processes(self):
  p=psutil.Process(self.identity['pid'])
  if p.create_time()!=self.identity['created']:raise RuntimeError('Backend PID identity changed')
  descendants=p.children(recursive=True)
  current={}
  for task in descendants:
   created=task.create_time()
   if self.monitor_job is not None and self.monitor_job.owns(task.pid,created):continue
   current[str(task.pid)]=created
  if current!=self.identity['children']:raise RuntimeError('Backend process tree changed; activity coverage uncertain')
  for pid,created in self.additional_activity.items():
   if psutil.Process(pid).create_time()!=created:raise RuntimeError('External GPU process identity changed')
 def observe_jobs(self,counts):
  row={'time':time.time(),'counts':deepcopy(counts)}
  self.job_history.append(row);self.job_history=self.job_history[-6:];self.jobs_last=time.monotonic()
  reason=self.policy.jobs(counts)
  if reason:self.abort(reason)
  return row
 def __enter__(self):
  try:return self._start()
  except Exception:
   self.__exit__(None,None,None)
   raise
 def _start(self):
  self.folder.mkdir(exist_ok=True);self.sf=(self.folder/'SYSTEM.jsonl').open('w');self.gf=(self.folder/'GPU.csv').open('w');self.af=(self.folder/'ACTIVITY.jsonl').open('w');self.jf=(self.folder/'JOBS.jsonl').open('w');self.ef=(self.folder/'activity-helper-stderr.log').open('w')
  # Attach before helper execution when supervised. Detached, redirected IO
  # avoids console allocation before attachment; no name-based exemptions.
  flags=0x0000000C if self.monitor_job is not None else 0x00000008
  self.gpu=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits','-lms','500'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,creationflags=flags)
  if self.monitor_job is not None:self.monitor_job.attach(self.gpu.pid);self.monitor_job.resume(self.gpu.pid)
  ids=','.join([str(self.identity['pid']),*self.identity['children'],*[str(pid) for pid in self.additional_activity]])
  # Windows PowerShell can exit successfully WITHOUT running -File when
  # DETACHED_PROCESS is used. Suspend a hidden console launch instead; attach
  # before resume so its console host also inherits verified job membership.
  activity_flags=0x08000004 if self.monitor_job is not None else 0x08000000
  self.activity_proc=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R/'gpu_activity.ps1'),'-TargetIds',ids],stdout=subprocess.PIPE,stderr=self.ef,text=True,encoding='utf-8-sig',creationflags=activity_flags)
  if self.monitor_job is not None:self.monitor_job.attach(self.activity_proc.pid);self.monitor_job.resume(self.activity_proc.pid)
  def gpu():
   for line in self.gpu.stdout:
    if self.stop.is_set():break
    self.gf.write(line);self.gf.flush()
    try:self.free_gpu=int(line.split(',')[2]);self.gpu_last=time.monotonic()
    except (ValueError,IndexError):self.abort('Invalid GPU memory sample')
   if not self.stop.is_set():self.abort('GPU memory monitor ended')
  def activity():
   for line in self.activity_proc.stdout:
    with self.lock:
     if self.stop.is_set():break
     self.af.write(line);self.af.flush()
     try:
      x=json.loads(line)
      self.observe_activity(x)
     except Exception as e:self.abort('Cannot decode GPU activity: '+str(e))
   if not self.stop.is_set():self.abort('GPU activity monitor ended')
  def jobs():
   while not self.stop.is_set():
    try:
     # Serialize ownership discovery with the runner's spawn/attach sequence.
     # Only held own worker/monitor subtrees are excluded; new unknown children
     # still invalidate the original activity-coverage snapshot.
     with self.lock:
      if self.stop.is_set():break
      self.verify_processes()
     counts=job_counts();row=self.observe_jobs(counts);self.jf.write(json.dumps(row)+'\n');self.jf.flush()
    except Exception as e:self.abort('Cannot establish backend/job state: '+str(e))
    self.stop.wait(1)
  def memory():
   psutil.cpu_percent()
   while not self.stop.is_set():
    m=psutil.virtual_memory();x={'time':time.time(),'ram_available':m.available,'ram_used':m.used,'cpu_percent':psutil.cpu_percent(),'gpu_free_mib':self.free_gpu,'backend_quiet_samples':self.policy.quiet}
    if self.proc is not None:
     try:
      a=psutil.Process(self.proc.pid).memory_info();x.update(rss=a.rss,peak_wset=getattr(a,'peak_wset',None),vms=a.vms)
     except psutil.Error:pass
    self.sf.write(json.dumps(x)+'\n');self.sf.flush();reason=self.policy.resources(m.available,self.free_gpu)
    if reason:self.abort(reason)
    if self.desktop_experiment is not None:
     try:self.desktop_experiment.sample(self)
     except Exception as e:
      if not self.stop.is_set():self.abort('Student 1 research monitoring failed: '+str(e))
    now=time.monotonic()
    for name,last in [('GPU memory',self.gpu_last),('GPU activity',self.activity_last),('job',self.jobs_last)]:
     if (last is None and now-self.started>30) or (last is not None and now-last>STALE):self.abort(name+' measurement unavailable/stale')
    self.stop.wait(.25)
  for fn in [gpu,activity,jobs,memory]:
   t=threading.Thread(target=fn,daemon=True);self.threads.append(t);t.start()
  return self
 def safe(self):
  if self.unsafe:raise RuntimeError('Safety stop: '+self.unsafe['reason'])
  now=time.monotonic()
  if any(not budgets.number(x) or not 0<=now-x<STALE for x in [self.gpu_last,self.activity_last,self.jobs_last]):raise RuntimeError('Reliable fresh measurements unavailable')
  self._resource_snapshot()
  if self.desktop_experiment is not None:self.desktop_experiment.check(self)
  # An observer may have stopped the worker while the identity scan ran.
  if self.unsafe:raise RuntimeError('Safety stop: '+self.unsafe['reason'])
  now=time.monotonic()
  if any(not budgets.number(x) or not 0<=now-x<STALE for x in [self.gpu_last,self.activity_last,self.jobs_last]):raise RuntimeError('Reliable fresh measurements unavailable')
 def admission_intervals(self):
  return self.policy.quiet if self.desktop_experiment is None else self.desktop_experiment.valid_intervals
 def _resource_snapshot(self):
  # The background sampler may not yet have acted on the latest GPU reading.
  # Enforce the SAME existing floors synchronously at every safety boundary.
  try:available=psutil.virtual_memory().available
  except Exception as error:raise RuntimeError('RAM telemetry unavailable; safety state unverified') from error
  free=self.free_gpu
  if not budgets.number(available) or available<0 or type(free) is not int or free<0:
   raise RuntimeError('Invalid RAM/VRAM telemetry; safety state unverified')
  reason=self.policy.resources(available,free)
  if reason:raise RuntimeError('Safety stop: '+reason)
  return available,free
 def preflight(self):
  deadline=time.monotonic()+60
  while time.monotonic()<deadline:
   if self.unsafe:raise RuntimeError('Preflight stop: '+self.unsafe['reason'])
   if self.admission_intervals()>=QUIET and all(x is not None for x in [self.gpu_last,self.activity_last,self.jobs_last]):
    self.safe()
    if self.preload_policy!=budgets.PRODUCTION:return self._offline_preflight()
    available,free=self._resource_snapshot()
    if available<8*2**30:raise RuntimeError('Preload available RAM below8GiB; model not started')
    if self.admission_intervals()<QUIET:raise RuntimeError('Quiet GPU activity no longer established' if self.desktop_experiment is None else 'Required valid GPU intervals no longer established')
    result={'time':time.time(),'available_ram_gib':available/2**30,'gpu_free_mib':free,'consecutive_quiet_activity_samples':self.policy.quiet,'backend_identity':self.identity}
    if self.desktop_experiment is not None:result.update(experimental_policy=self.desktop_experiment.VERSION,consecutive_valid_activity_samples=self.desktop_experiment.valid_intervals)
    return result
   self.stop.wait(.1)
  raise RuntimeError('Five valid quiet GPU intervals not established within60seconds')
 def _preload_sample(self):
  if self.stop.is_set():raise RuntimeError('Preload monitoring stopped')
  self.safe()
  if self.policy.quiet<QUIET:raise RuntimeError('Quiet GPU activity no longer established')
  row=budgets.memory_budget();now=time.monotonic();p=self.preload_policy
  if (not all(budgets.number(row.get(k)) for k in ('sampled_at','available_ram_gib','commit_headroom_gib'))
      or not 0<=now-row['sampled_at']<=1 or not budgets.number(self.free_gpu)):
   raise RuntimeError('Invalid or stale preload memory telemetry')
  if row['available_ram_gib']<p.ram_gib:raise RuntimeError('Preload available RAM below selected policy')
  if row['commit_headroom_gib']<p.commit_gib:raise RuntimeError('Preload commit headroom below selected policy')
  if self.free_gpu<p.free_vram_mib:raise RuntimeError('Preload free VRAM below selected policy')
  return dict(**row,gpu_free_mib=self.free_gpu)
 def _offline_preflight(self):
  p=self.preload_policy;rows=[self._preload_sample()];start=rows[0]['sampled_at']
  for i in range(1,p.stability_seconds+1):
   if self.stop.wait(max(0,start+i-time.monotonic())):raise RuntimeError('Preload monitoring stopped')
   row=self._preload_sample();elapsed=row['sampled_at']-rows[-1]['sampled_at']
   if not 0.9<=elapsed<=1.5:raise RuntimeError('Missing or inconsistent stability-window telemetry')
   rows.append(row)
  if p.stability_seconds:
   if rows[-1]['sampled_at']-start<p.stability_seconds:raise RuntimeError('Incomplete memory-stability window')
   if max(r['available_ram_gib'] for r in rows)-rows[-1]['available_ram_gib']>p.max_ram_drop_gib:
    raise RuntimeError('Peak-to-final RAM decrease exceeds selected stability veto')
  result=dict(time=time.time(),**{k:v for k,v in rows[-1].items() if k!='sampled_at'},
      consecutive_quiet_activity_samples=self.policy.quiet,backend_identity=self.identity,
      resource_policy=asdict(p),memory_stability=rows,admission_monotonic=rows[-1]['sampled_at'])
  self.recheck_preload(result)
  return result
 def recheck_preload(self,preflight):
  """Fresh snapshot, not a second stability window or reusable authorization."""
  if self.preload_policy==budgets.PRODUCTION:raise ValueError('Offline recheck requires an offline policy')
  if preflight.get('resource_policy')!=asdict(self.preload_policy):raise RuntimeError('Preload policy mismatch')
  now=time.monotonic();issued=preflight.get('admission_monotonic')
  if not budgets.number(issued) or not 0<=now-issued<=3:raise RuntimeError('Preflight expired;no automatic resampling')
  row=self._preload_sample();rows=preflight.get('memory_stability',[]);p=self.preload_policy
  if len(rows)!=p.stability_seconds+1:raise RuntimeError('Missing stability-window evidence')
  if p.stability_seconds and max(r['available_ram_gib'] for r in rows)-row['available_ram_gib']>p.max_ram_drop_gib:
   raise RuntimeError('RAM stability deteriorated after preflight')
  return row
 def __exit__(self,*exc):
  # Finish any in-flight native ownership observation before helpers exit.
  # Pending observers recheck stop under this same lock before querying them.
  with self.lock:self.stop.set()
  for p in [self.gpu,self.activity_proc]:
   if p is not None and p.poll() is None:p.terminate()
  for p in [self.gpu,self.activity_proc]:
   if p is not None:
    try:p.wait(timeout=10)
    except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
  for t in self.threads:t.join(timeout=5)
  for name in ['sf','gf','af','jf','ef']:
   f=getattr(self,name,None)
   if f is not None:f.close()
  # Capture bounded private stderr before TemporaryDirectory removes the files.
  # Saved public status never includes these paths, PIDs or raw diagnostics.
  try:
   with (self.folder/'activity-helper-stderr.log').open('rb') as stream:
    stream.seek(0,2);size=stream.tell();stream.seek(max(0,size-2048))
    self.activity_stderr_tail=stream.read(2048).decode('utf-8',errors='replace')
  except OSError:self.activity_stderr_tail=''
  if self.desktop_experiment is not None:self.desktop_experiment.retain(self)
