"""Inactive candidate-specific worker. Import/prepare never launches native code.

run_once is reserved for separately authorized real testing. CPU tests inject all
process/HTTP/guard/monitor dependencies. No production runner or globals changed.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from hashlib import file_digest, sha256
from pathlib import Path
from threading import Event, Lock, RLock, Thread
import ctypes
import csv
import json
import math
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import outfit_review_model_pilot as pilot
from app.application.outfit_review import preload_policy as budgets

MODEL_BYTES=1280835840
MODEL_SHA='aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223'
NATIVE_SHA='38c5affb81c9a8f88f5538c7d11bc445e13bc46a2c6eda05694b8b31a8d45995'
TEMPLATE_SHA='7f0e529032c25183bcd66c7f238da2d377f43be754a94e2725a58c4e16d2ed67'
LOCAL_LOCK=Lock()
GIB=2**30


@dataclass(frozen=True)
class ResourceProfile:
    name: str='qwen35-2b-initial-conservative'
    preload_ram_gib: float=8
    preload_is_temporary: bool=True
    runtime_ram_gib: float=2
    runtime_commit_headroom_gib: float=2
    runtime_free_vram_mib: int=512
    initial_free_vram_mib: int=3584
    quiet_samples: int=5
    preload_commit_headroom_gib: float=0
    stability_seconds: int=0
    max_peak_to_last_ram_drop_gib: float=0


INITIAL_PROFILE=ResourceProfile()
EXPERIMENTAL_PROFILE=ResourceProfile(name=budgets.OFFLINE_EXPERIMENTAL.name,preload_ram_gib=7,
    preload_commit_headroom_gib=6,stability_seconds=10,max_peak_to_last_ram_drop_gib=0.5)


def validate_profile(profile):
    if type(profile) is not ResourceProfile or profile not in (INITIAL_PROFILE,EXPERIMENTAL_PROFILE):
        raise ValueError('Unsupported immutable offline resource profile')
    if (any(not budgets.number(getattr(profile,k)) for k in ('preload_ram_gib','runtime_ram_gib',
        'runtime_commit_headroom_gib','preload_commit_headroom_gib','max_peak_to_last_ram_drop_gib'))
        or any(type(getattr(profile,k)) is not int for k in ('stability_seconds','quiet_samples','initial_free_vram_mib','runtime_free_vram_mib'))
        or type(profile.preload_is_temporary) is not bool):raise ValueError('Invalid resource profile types')


def selected_preload(profile):
    validate_profile(profile)
    return budgets.OFFLINE_EXPERIMENTAL if profile==EXPERIMENTAL_PROFILE else budgets.OFFLINE_INITIAL


def paths():
    cache=Path(os.environ['LOCALAPPDATA'])/'SmartWardrobe/model-cache'
    return cache/'phase3kj/qwen35-2b'/pilot.MODEL['filename'],cache/'phase3b/cuda/llama-server.exe'


def hash_file(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()


def verify_artifacts(model,executable):
    """Raw byte hashing is CPU-only;no tensor parsing,loading or execution."""
    if model.stat().st_size!=MODEL_BYTES or hash_file(model)!=MODEL_SHA:
        raise ValueError('Candidate differs from exact approved2B artifact')
    if hash_file(executable)!=NATIVE_SHA:
        raise ValueError('Existing native executable identity differs')
    return dict(model_sha256=MODEL_SHA,model_bytes=MODEL_BYTES,runtime_sha256=NATIVE_SHA,
        model_stat=[model.stat().st_size,model.stat().st_mtime_ns],
        architecture='qwen35',layers=24,embedded_template_sha256=TEMPLATE_SHA,
        identity_basis='StageA1 bounded metadata inspection bound by the complete verified file hash')


def command(model,executable,port):
    if type(port) is not int or not 1024<=port<=65535:raise ValueError('Invalid owned-worker port')
    return [str(executable),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--no-webui',
        '--ctx-size','4096','--parallel','1','--threads','4','--batch-size','128','--ubatch-size','128',
        '--gpu-layers','all','--flash-attn','on','--fit','off','--cache-ram','0','--jinja',
        '--chat-template-kwargs','{"enable_thinking":false}','--reasoning','off','--verbosity','0']


def prepare(case,model=None,executable=None,*,profile=INITIAL_PROFILE):
    validate_profile(profile)
    model_default,exe_default=paths()
    model=model or model_default;executable=executable or exe_default
    v=pilot.plan(case)
    if profile==EXPERIMENTAL_PROFILE:
        v['prerequisites']={**v['prerequisites'],
            'preload_ram_gib':profile.preload_ram_gib,'preload_commit_headroom_gib':profile.preload_commit_headroom_gib,
            'stability_seconds':profile.stability_seconds,'max_peak_to_last_ram_drop_gib':profile.max_peak_to_last_ram_drop_gib}
    return dict(case=case,plan=v,resource_profile=asdict(profile),
        candidate=dict(model='Qwen3.5-2B',quantization='Q4_K_M',repository=pilot.MODEL['repo'],
            revision=pilot.MODEL['revision'],weights_sha256=MODEL_SHA,bytes=MODEL_BYTES,
            architecture='qwen35',layers=24,embedded_template_sha256=TEMPLATE_SHA,projector=None),
        runtime=dict(executable=str(executable),sha256=NATIVE_SHA,build='b12359-b1b770d90'),
        proposed_command_port_placeholder=command(model,executable,49152),
        status='CPU_PREPARED_NOT_LOADED',actual_prompt_tokens=None)


def prepare_for_profile(case,feedback_profile='baseline_a3',model=None,executable=None,*,profile=INITIAL_PROFILE):
    validate_profile(profile)
    if feedback_profile==budgets.C1_PROFILE:
        if case not in budgets.C1_CASES or profile!=EXPERIMENTAL_PROFILE:
            raise ValueError('Executable C1 preparation requires an approved frozen case and the experimental offline policy')
        import outfit_review_commentary_prompt_c1 as c1
        return c1.prepare(case,model=model,executable=executable)
    base=prepare(case,model,executable,profile=profile)
    if feedback_profile=='baseline_a3':return base
    import outfit_review_separated_feedback as commentary
    if feedback_profile!=commentary.PROFILE:raise ValueError('Unknown offline feedback experiment profile')
    p=base['plan'];p['authoritative_source_payload']=p['source_payload']
    p['source_payload']=commentary.model_input(case);p['messages']=commentary.messages(case)
    p['messages_sha256']=pilot.digest(p['messages']);p['max_tokens']=commentary.OUTPUT_TOKENS;p['word_target']=[50,90]
    p['request_settings']={**p['request_settings'],'messages':p['messages'],'max_tokens':commentary.OUTPUT_TOKENS,
        'response_format':{'type':'json_schema','json_schema':{'name':'optional_styling_a4','strict':True,'schema':commentary.schema(case)}}}
    p['prompt_utf8_bytes']=len(json.dumps(p['messages'],ensure_ascii=False).encode())
    base['feedback_profile']=feedback_profile;base['deterministic_preview']=commentary.compose(case)
    return base


def execution_binding(prepared,experiment_id):
    """Portable identity binding; paths are verified separately by artifact SHA."""
    p=prepared['plan']
    return dict(feedback_profile=prepared['feedback_profile'],case=prepared['case'],experiment_id=experiment_id,
        model_sha256=prepared['candidate']['weights_sha256'],runtime_sha256=prepared['runtime']['sha256'],
        input_sha256=p['messages_sha256'],source_identities=p['source_identities'],
        resource_profile_sha256=pilot.digest(prepared['resource_profile']),
        preload_policy=asdict(selected_preload(EXPERIMENTAL_PROFILE)),
        runtime_settings_sha256=pilot.digest(dict(context=p['context'],worker_settings=p['worker_settings'])),
        request_settings_sha256=pilot.digest(p['request_settings']))


def check_task_budget(tokens,output_cap):
    if output_cap not in (256,384) or type(tokens) is not int or not 1<=tokens or tokens+output_cap+64>4096:
        raise ValueError('Actual prompt/output budget does not fit;no source truncation')


def require_approval(approval,case,feedback_profile='baseline_a3',*,profile=INITIAL_PROFILE):
    validate_profile(profile)
    allowed_cases=budgets.C1_CASES if feedback_profile==budgets.C1_PROFILE else ('R01','A01')
    if not isinstance(approval,dict) or approval.get('stage')!='A' or approval.get('model')!='qwen35_2b' or approval.get('games_closed') is not True:
        raise PermissionError('Separate model-loading/inference approval and games-closed confirmation required')
    cases=approval.get('cases',());limit=approval.get('maximum_calls')
    if (approval.get('mode') not in ('load-only','feedback') or type(limit) is not int or limit not in (1,2)
        or not isinstance(cases,(list,tuple)) or not 1<=len(cases)<=limit or len(set(cases))!=len(cases)
        or not set(cases)<=set(allowed_cases) or case not in cases):
        raise PermissionError('Only explicitly approved cases within the selected offline profile scope are allowed')
    if not isinstance(approval.get('experiment_id'),str) or not approval['experiment_id'].isalnum() or len(approval['experiment_id'])>64:
        raise PermissionError('Bounded distinct experiment identity required')
    if feedback_profile!='baseline_a3' and approval.get('feedback_profile')!=feedback_profile:
        raise PermissionError('Separate approval for the changed commentary experiment profile required')
    if profile==EXPERIMENTAL_PROFILE and feedback_profile not in ('source_separated_commentary_a4',budgets.C1_PROFILE):
        raise PermissionError('Experimental resources are restricted to separately approved commentary tests')
    budgets.validate_offline_approval(selected_preload(profile),approval,case,MODEL_SHA)
    if feedback_profile==budgets.C1_PROFILE:
        # Includes full prompt/source/settings and resource binding, not merely IDs
        # that happen to be well formed. No artifact loading occurs here.
        expected=execution_binding(prepare_for_profile(case,feedback_profile,profile=profile),approval['experiment_id'])
        if approval.get('binding')!=expected:
            raise PermissionError('C1 authorization does not match current prompt/evidence/settings identities')


@contextmanager
def exclusive(lock_path):
    lock_path.parent.mkdir(parents=True,exist_ok=True)
    # Never remove another process/stale lease or retry automatically.
    with lock_path.open('x',encoding='utf-8') as f:f.write(str(os.getpid()))
    try:yield
    finally:lock_path.unlink()


def sample_system(worker=None):
    import psutil
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(n,ctypes.c_ulonglong) for n in
            ('total_phys','avail_phys','total_commit','avail_commit','total_virtual','avail_virtual','extended')]]
    m=Memory();m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise OSError('System memory telemetry unavailable')
    r=dict(time=time.time(),available_ram_gib=m.avail_phys/GIB,system_commit_used_gib=(m.total_commit-m.avail_commit)/GIB,
        commit_headroom_gib=m.avail_commit/GIB,system_cpu_percent=psutil.cpu_percent(),
        system_disk_read_bytes=getattr(psutil.disk_io_counters(),'read_bytes',None),
        paging_note='DiskIO is aggregate,not evidence of paging. Process fault count includes soft faults;hard-paging source is not established.')
    if worker:
        a=worker.memory_info()
        r.update(worker_rss_gib=a.rss/GIB,worker_private_commit_gib=a.private/GIB,
            worker_peak_working_set_gib=a.peak_wset/GIB,worker_peak_private_commit_gib=a.peak_pagefile/GIB,
            worker_cpu_percent=worker.cpu_percent(),worker_cpu_note='Per-process psutilCPU may exceed100percent across cores.',
            worker_page_faults=getattr(a,'num_page_faults',None))
    return r


def summarize(samples):
    def minimum(key,rows):return min((r[key] for r in rows if key in r),default=None)
    def maximum(key):return max((r[key] for r in samples if key in r),default=None)
    stages={name:next((r for r in reversed(samples) if r['stage']==name),None) for name in ('before_loading','after_loading','after_cleanup')}
    return dict(samples=len(samples),**stages,
        min_available_ram_gib=minimum('available_ram_gib',samples),
        min_inference_ram_gib=minimum('available_ram_gib',[r for r in samples if r['stage']=='inference']),
        peak_worker_working_set_gib=maximum('worker_peak_working_set_gib'),
        peak_worker_private_commit_gib=maximum('worker_peak_private_commit_gib'),
        min_commit_headroom_gib=minimum('commit_headroom_gib',samples),peak_system_commit_used_gib=maximum('system_commit_used_gib'),
        min_free_vram_mib=minimum('gpu_free_mib',samples),
        peak_system_cpu_percent=maximum('system_cpu_percent'),peak_worker_cpu_percent=maximum('worker_cpu_percent'),
        foreground_samples=[r['foreground'] for r in samples if 'foreground' in r],
        memory_note='Working set,private commit and system depletion overlap;never add them.',
        foreground_proxy_only=True,human_responsiveness_observation=None)


def gpu_summary(folder):
    path=folder/'GPU.csv'
    if not path.exists():return dict(available=False,note='No real GPU samples;CPU mock or guard did not start')
    with path.open() as f:rows=list(csv.reader(f))
    if not rows:return dict(available=False,note='No GPU samples retained')
    return dict(available=True,samples=len(rows),peak_whole_gpu_used_mib=max(float(r[1]) for r in rows),
        min_free_vram_mib=min(float(r[2]) for r in rows),peak_gpu_utilization_percent=max(float(r[3]) for r in rows),
        scope='Whole GPU,including desktop and other applications;sampled peaks are not exclusive model allocations.')


def threshold_proposal(runs,profile=INITIAL_PROFILE):
    """Analysis ONLY;never mutates a profile or lowers the native Guard floor."""
    validate_profile(profile)
    if len(runs)<2 or any(not r.get('completed') or not r.get('inference_performed') or not r.get('safety_passed') or r.get('human_responsive') is not True for r in runs):
        return dict(status='INSUFFICIENT_EVIDENCE',suggested_preload_gib=None,policy_changed=False)
    drops=[]
    for r in runs:
        t=r['telemetry'];before=t['before_loading']
        if not before or t['min_available_ram_gib'] is None or not t['after_cleanup']:
            return dict(status='INSUFFICIENT_EVIDENCE',suggested_preload_gib=None,policy_changed=False)
        drops.append(max(0,before['available_ram_gib']-t['min_available_ram_gib']))
    worst=max(drops)
    margin=max(1.0,worst*.25)
    return dict(status='PRELIMINARY_ANALYSIS_ONLY',suggested_preload_gib=math.ceil((profile.runtime_ram_gib+worst+margin)*4)/4,
        worst_observed_system_depletion_gib=worst,proposed_uncertainty_allowance_gib=margin,
        assumption='Margin max(1GiB,25percentdepletion) is a proposed analysis allowance,not a validated minimum. Background/paging/cleanup and further trials need review.',
        policy_changed=False,separate_approval_required=True)


class Monitor:
    def __init__(self,folder,guard,worker_list,*,sampler=sample_system,probe=pilot.foreground_probe):
        self.folder=folder;self.guard=guard;self.worker_list=worker_list;self.sampler=sampler;self.probe=probe
        self.worker=None;self.stage='before_loading';self.rows=[];self.stop=Event();self.thread=None;self.bad_foreground=0
        self.lock=RLock();self.file=None
    def sample(self,stage=None,foreground=False):
        with self.lock:
            if stage:self.stage=stage
            row=dict(**self.sampler(self.worker),stage=self.stage)
            if not all(budgets.number(row.get(k)) for k in ('available_ram_gib','commit_headroom_gib')):
                raise RuntimeError('Invalid candidate RAM/commit telemetry')
            if foreground:
                fg=self.probe();row['foreground']=fg
                if not fg.get('available'):raise RuntimeError('Foreground responsiveness telemetry unavailable')
                self.bad_foreground=0 if fg.get('responded') else self.bad_foreground+1
                if self.bad_foreground>=3:raise RuntimeError('Foreground application repeatedly unresponsive;stop owned worker')
            row['gpu_free_mib']=self.guard.free_gpu
            if not budgets.number(row['gpu_free_mib']) or row['gpu_free_mib']<512:
                raise RuntimeError('Candidate free VRAM below512MiB or invalid')
            self.rows.append(row)
            if self.file:self.file.write(json.dumps(row)+'\n');self.file.flush()
            if min(row['available_ram_gib'],row['commit_headroom_gib'])<2:raise RuntimeError('Independent runtime RAM/commit headroom below2GiB')
            allowed=set() if self.worker is None else {self.worker.pid,*[p.pid for p in self.worker.children(recursive=True)]}
            if set(self.worker_list())-allowed:raise RuntimeError('Another model worker appeared')
            return row
    def __enter__(self):
        self.file=(self.folder/'CANDIDATE_TELEMETRY.jsonl').open('x',encoding='utf-8')
        try:self.sample('before_loading',foreground=True)
        except BaseException:self.file.close();raise
        def loop():
            while not self.stop.wait(.5):
                try:self.sample(foreground=True)
                except Exception as exc:self.guard.abort(str(exc));return
        self.thread=Thread(target=loop,daemon=True);self.thread.start();return self
    def __exit__(self,*args):
        self.stop.set();self.thread.join(3);self.file.close()


class NativeHTTP:
    def __init__(self,proc,port,folder,guard):self.proc=proc;self.port=port;self.folder=folder;self.guard=guard
    def __call__(self,endpoint,body=None,timeout=5):
        import psutil
        self.guard.safe()
        allowed={self.proc.pid,*[p.pid for p in psutil.Process(self.proc.pid).children(recursive=True)]}
        listeners={c.pid for c in psutil.net_connections(kind='tcp') if c.status=='LISTEN' and c.laddr.port==self.port}
        if not listeners or not listeners<=allowed:raise OSError('HTTP port is not owned by this candidate worker')
        data=None if body is None else json.dumps(body).encode()
        request=urllib.request.Request(f'http://127.0.0.1:{self.port}'+endpoint,data=data,headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request,timeout=timeout) as response:raw=response.read(262145)
        except urllib.error.HTTPError as exc:
            (self.folder/('HTTP_ERROR_'+endpoint.strip('/').replace('/','_')+'.bin')).write_bytes(exc.read(262145));raise
        if endpoint!='/health':(self.folder/(endpoint.strip('/').replace('/','_')+'_RAW.bin')).write_bytes(raw)
        if len(raw)>262144:raise ValueError('Bounded HTTP response exceeded')
        return json.loads(raw)


def _cleanup(proc):
    if proc is None:return
    if proc.poll() is None:proc.terminate()
    try:proc.wait(timeout=15)
    except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)
    if proc.poll() is None:raise RuntimeError('Owned worker cleanup did not establish exit')


def run_once(case,folder,approval,*,profile=INITIAL_PROFILE,feedback_profile='baseline_a3',backend_pid=None,model=None,executable=None,
             _scope=None,_verify=verify_artifacts,_spawn=None,_http=NativeHTTP,
             _monitor=None,_workers=None,_jobs=None,_foreground=None,_identity=None,_worker_process=None,
             _lock_path=None,_clock=time.monotonic,_sleep=time.sleep):
    """Future-only execution. CPU preparation NEVER calls this with real hooks."""
    require_approval(approval,case,feedback_profile,profile=profile);validate_profile(profile)
    injected_hooks=_scope is not None or _spawn is not None or _monitor is not None
    folder=Path(folder)
    if folder.resolve().is_relative_to(pilot.BACKEND.parent.resolve()):raise ValueError('Evidence must remain outside the repository')
    if not LOCAL_LOCK.acquire(blocking=False):raise RuntimeError('Another candidate test is active')
    proc=None;telemetry=None;outcome=None;began=_clock();stage='verification';primary_failure=None;cleanup_in_progress=False
    try:
        # No environment/guard/native initialization before explicit approval.
        import psutil
        _spawn=_spawn or subprocess.Popen;_monitor=_monitor or Monitor
        if _scope is None:
            from app.infrastructure.environment import load_local_environment
            load_local_environment()
            from app.application.outfit_review import guard
            _scope=pilot.guarded_scope;_jobs=guard.job_counts;_identity=guard.discover_backend
        _workers=_workers or (lambda:[p.pid for p in psutil.process_iter(['name']) if p.info['name'] and p.info['name'].lower()=='llama-server.exe'])
        _foreground=_foreground or (lambda:pilot.foreground_probe().get('responded') is True)
        _worker_process=_worker_process or psutil.Process
        if backend_pid is None:backend_pid=next(c.pid for c in psutil.net_connections(kind='tcp') if c.status=='LISTEN' and c.laddr.port==8000)
        identity=_identity(backend_pid)
        model_default,exe_default=paths();model=model or model_default;executable=executable or exe_default
        prepared=prepare_for_profile(case,feedback_profile,model,executable,profile=profile);artifact=_verify(model,executable)
        folder.mkdir(parents=True,exist_ok=False)
        def save(name,value):(folder/name).write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8')
        save('PREPARED.json',prepared);save('ARTIFACTS.json',artifact)
        lease=_lock_path or Path(tempfile.gettempdir())/'SmartWardrobe/qwen35-evaluation.lock'
        # Separate immutable experiment/case marker prevents same approval from
        # silently being replayed in a different output folder.
        ledger=Path(lease).parent/'qwen35-attempts'/approval['experiment_id']
        with exclusive(Path(lease)):
            if feedback_profile==budgets.C1_PROFILE:
                ledger.mkdir(parents=True,exist_ok=False) # C1 cannot reuse any prior experiment,even another case.
            else:ledger.mkdir(parents=True,exist_ok=True)
            with (ledger/(case+'.json')).open('x',encoding='utf-8') as f:json.dump(dict(case=case,folder=str(folder)),f)
            try:
                stage='preflight'
                with _scope(folder,identity,prepared['plan'],approval,jobs=_jobs,workers=_workers,foreground_ok=_foreground,
                            preload_policy=selected_preload(profile)) as (g,lifetime,preflight):
                    save('PREFLIGHT.json',preflight)
                    with _monitor(folder,g,_workers) as monitor:
                        telemetry=monitor
                        if monitor.rows[-1]['available_ram_gib']<profile.preload_ram_gib or g.free_gpu<profile.initial_free_vram_mib:
                            raise RuntimeError('Initial preload resources fell below conservative profile;model not started')
                        if monitor.rows[-1]['commit_headroom_gib']<profile.preload_commit_headroom_gib:
                            raise RuntimeError('Initial preload commit headroom fell below selected policy;model not started')
                        with socket.socket() as reserve:reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
                        cmd=command(model,executable,port);save('COMMAND.json',cmd)
                        current=model.stat()
                        if [current.st_size,current.st_mtime_ns]!=artifact['model_stat']:raise ValueError('Candidate changed after verification')
                        with (folder/'native.log').open('x',encoding='utf-8') as native:
                            try:
                                stage='loading'
                                monitor.sample('loading');loading=_clock()
                                with monitor.lock,g.lock:
                                    if feedback_profile==budgets.C1_PROFILE:
                                        require_approval(approval,case,feedback_profile,profile=profile)
                                    if profile==EXPERIMENTAL_PROFILE or not injected_hooks:
                                        g.recheck_preload(preflight)
                                        pilot.admission(prepared['plan'],approval,preflight,jobs=_jobs(),workers=_workers(),
                                            foreground_ok=_foreground(),preload_policy=selected_preload(profile))
                                        if _identity(backend_pid)!=identity:raise RuntimeError('Backend identity changed before spawn')
                                        # Recheck after synchronous identity/job/foreground work too.
                                        latest=g.recheck_preload(preflight);save('PRESPAWN_RESOURCES.json',latest)
                                    proc=_spawn(cmd,cwd=executable.parent,stdout=native,stderr=subprocess.STDOUT,creationflags=0x0000000C)  # Suspended + detached; attach before execution.
                                    g.attach(proc);lifetime.attach(proc.pid);lifetime.resume(proc.pid)
                                    monitor.worker=_worker_process(proc.pid);monitor.worker.cpu_percent()
                                http=_http(proc,port,folder,g);deadline=_clock()+180
                                while True:
                                    g.safe()
                                    if proc.poll() is not None:raise RuntimeError('Candidate worker ended during startup')
                                    try:
                                        if http('/health').get('status')=='ok':break
                                    except (OSError,ValueError):pass
                                    if _clock()>deadline:raise TimeoutError('Candidate startup deadline')
                                    _sleep(.5)
                                load_seconds=_clock()-loading;monitor.sample('after_loading')
                                outcome=dict(case=case,loaded=True,inference_performed=False,load_seconds=load_seconds,
                                    provenance=dict(candidate=prepared['candidate'],runtime=prepared['runtime'],command=cmd,
                                        input_sha256=prepared['plan']['messages_sha256'],resource_profile=asdict(profile)))
                                if approval['mode']=='feedback':
                                    stage='template_rendering'
                                    messages=prepared['plan']['messages']
                                    rendered=http('/apply-template',dict(messages=messages,chat_template_kwargs={'enable_thinking':False}))['prompt']
                                    if not isinstance(rendered,str) or not rendered.endswith('<|im_start|>assistant\n<think>\n\n</think>\n\n'):
                                        raise ValueError('Actual embedded non-thinking template suffix differs;stop without substitution')
                                    save('RENDERED_PROMPT.json',dict(prompt=rendered,sha256=sha256(rendered.encode()).hexdigest()))
                                    stage='tokenization'
                                    tokens=http('/tokenize',dict(content=rendered,add_special=True,parse_special=True))['tokens']
                                    if not isinstance(tokens,list) or any(type(t) is not int or t<0 for t in tokens):raise ValueError('Invalid actual tokenizer result')
                                    cap=prepared['plan']['max_tokens'];check_task_budget(len(tokens),cap)
                                    save('PROMPT_BUDGET.json',dict(actual_prompt_tokens=len(tokens),output_limit=cap,context=4096))
                                    request={**prepared['plan']['request_settings'],'max_tokens':cap};save('REQUEST.json',request)
                                    outcome['provenance']['settings_sha256']=sha256(json.dumps(dict(request=request,command=cmd),sort_keys=True).encode()).hexdigest()
                                    if feedback_profile==budgets.C1_PROFILE:
                                        require_approval(approval,case,feedback_profile,profile=profile)
                                    stage='inference';monitor.sample('inference');started=_clock()
                                    response=http('/v1/chat/completions',request,timeout=300) # EXACTLY ONE generation POST.
                                    seconds=_clock()-started;g.safe();save('FULL_RESPONSE.json',response)
                                    choice=response['choices'][0];raw=choice['message']['content']
                                    if choice['message'].get('reasoning_content') or '<think>' in raw:raise ValueError('Unexpected reasoning output in non-thinking test')
                                    metrics=dict(load_seconds=load_seconds,inference_seconds=seconds,usage=response.get('usage'),timings=response.get('timings'))
                                    if feedback_profile=='baseline_a3':
                                        feedback=pilot.record(prepared['plan'],raw,finish_reason=choice['finish_reason'],actual_prompt_tokens=len(tokens),metrics=metrics)
                                    else:
                                        import outfit_review_separated_feedback as commentary
                                        feedback=commentary.record(case,raw,choice['finish_reason'],metrics)
                                    outcome['provenance']['feedback_profile']=feedback_profile
                                    outcome.update(inference_performed=True,inference_seconds=seconds,feedback=feedback)
                            except BaseException as exc:
                                primary_failure=dict(stage=stage,type=type(exc).__name__,reason=str(exc))
                                raise
                            finally:
                                cleanup_in_progress=True
                                # Cleanup cannot depend on telemetry succeeding.
                                # Serialize against sampling a just-exited process.
                                with monitor.lock:
                                    try:
                                        if proc is not None and proc.poll() is None:monitor.sample('cleanup')
                                    finally:
                                        _cleanup(proc)
                                        monitor.worker=None
                                monitor.sample('after_cleanup_immediate')
                                _sleep(1) # allow existing guard GPU telemetry to refresh
                                monitor.sample('after_cleanup')
                                cleanup_in_progress=False
                # A late guard/lifetime-exit failure must never leave a success
                # record. All owned scopes have exited before RESULT is written.
                metrics=dict(**summarize(telemetry.rows),gpu=gpu_summary(folder))
                save('TELEMETRY_SUMMARY.json',metrics)
                outcome.update(total_seconds=_clock()-began,telemetry=metrics,
                    completed=not outcome['inference_performed'] or outcome['feedback']['complete'],
                    safety_passed=True,human_responsive=None,
                    execution_backend='INJECTED_CPU_TEST_HOOKS' if injected_hooks else 'REAL_APPROVED_OFFLINE_NATIVE_WORKER')
                save('RESULT.json',outcome)
                return outcome
            except BaseException as exc:
                cleanup_failure=None
                try:_cleanup(proc)
                except Exception as cleanup_exc:cleanup_failure=dict(type=type(cleanup_exc).__name__,reason=str(cleanup_exc))
                save('FAILURE.json',dict(type=type(exc).__name__,reason=str(exc),elapsed_seconds=_clock()-began,
                    stage='cleanup' if cleanup_in_progress else stage,preceding_failure=primary_failure,
                    telemetry=summarize(telemetry.rows) if telemetry else None,gpu=gpu_summary(folder),partial_result=outcome,
                    cleanup_failure=cleanup_failure,no_retry=True))
                raise
    finally:LOCAL_LOCK.release()


if __name__=='__main__':
    # Preparation only. No run/approval flag is accepted by this CLI.
    import argparse
    parser=argparse.ArgumentParser(description='CPU-only candidate adapter plan;no model execution')
    parser.add_argument('output',type=Path);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    for case in ('R01','A01','W01','M01','U01','S01'):
        (args.output/(case+'.json')).write_text(json.dumps(prepare(case),indent=2),encoding='utf-8')
