"""E18.7 private one-use research task. No model runs at import/prepare/authorize.

Only execute() invokes the existing extractor, INSIDE the owning backend process.
No wardrobe, review store, upload-attempt or history writer is imported here.
"""
from hashlib import sha256
from hashlib import file_digest
from pathlib import Path
from threading import RLock, Event, Thread
from contextvars import ContextVar
import json
import logging
import math
import os
import re
import secrets
import shutil
import time
import sys
import traceback
from importlib.metadata import version as package_version, PackageNotFoundError

import psutil

from app.application.outfit_review import guard as g
from app.application.outfit_review import preload_policy as budgets
from app.application.outfit_review.readiness_windows import WindowsProbe
from app.development.outfit_review_pilot import student1_runtime as runtime
from app.development.outfit_review_pilot.student1_worker import source_hashes, WEIGHTS_SHA

VERSION='student1-desktop-one-use-e18-7-next-v1'
STORE_DIRECTORY='student1-desktop-experiment-e18-7-next-v1'
FLAG='SMART_WARDROBE_STUDENT1_DESKTOP_EXPERIMENT'
BACKEND=Path(__file__).resolve().parents[2]
SOURCE=dict(original_sha256='06708a4d926033ee6fe19609e35e1ae5c98340d010fea9c5da1e4ed6ea0f96f1',
    stored_png_sha256='c7937f0d389e5f15660841965729b7ab26630af9a95b564df214e8256daed336',
    pixels_sha256='0daae6b3fd3e5019f98ced88a0d9c541f9d41238c1fae1da3074cb22282fff4c',width=608,height=1080)
POLICY=dict(version=VERSION,preload_ram_gib=8,runtime_ram_gib=2,runtime_free_vram_mib=512,
    valid_intervals=5,original_activity_percent=.1,timeout_seconds=180,maximum_calls=1,retries=0,
    unclassified_engine_policy='valid-exact-zero-only',engine_identity_comparison='ascii-case-only')
_SEAL=object()
CONSENT_FIELDS=('execution_permitted','games_closed','jobs_idle','accept_desktop_risk')
_COORDINATOR=RLock()
_IN_FLIGHT=0
_ACTIVE=None
CURRENT_GPU_REQUEST=ContextVar('wardrobe_gpu_request',default=None)
_LOG=logging.getLogger(__name__)


async def request_barrier(request,call_next):
    """Research-only exclusion for model setup that precedes inference locks.

    Existing queued/background jobs are separately rejected by job_counts. This
    tracks synchronous GPU-entry requests and prevents new ones while reserved.
    Read/status/cancellation traffic stays available. No source/model changes.
    """
    from starlette.responses import JSONResponse
    global _IN_FLIGHT
    path=request.url.path
    gpu_entry=request.method=='POST' and not path.endswith('/cancel') and (
        path.startswith(('/api/v1/processing/','/api/v1/visualisations')) or
        (path.startswith(('/api/v1/outfit-reviews','/api/v1/outfit-review-pilot')) and path.endswith(('/analyze','/review','/extract'))))
    if not gpu_entry:return await call_next(request)
    with _COORDINATOR:
        if _ACTIVE is not None:return JSONResponse({'detail':'Another coordinated AI task holds GPU admission'},status_code=409)
        _IN_FLIGHT+=1
    token=CURRENT_GPU_REQUEST.set(object())
    try:return await call_next(request)
    finally:
        CURRENT_GPU_REQUEST.reset(token)
        with _COORDINATOR:_IN_FLIGHT-=1


def coordinator_coverage():
    from app.application.ports.visualisation_repository import runtime as visualisation_runtime
    from app.infrastructure.ai.gpu_runtime import gpu_inference_slot
    if visualisation_runtime().gpu_slot is not gpu_inference_slot:
        raise RuntimeError('Configured VTON coordinator cannot be verified')


def digest(value):return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def enabled():
    return os.getenv('SMART_WARDROBE_ENVIRONMENT','').lower()=='development' and os.getenv(FLAG)==VERSION


def require_enabled():
    if not enabled():raise PermissionError('Student 1 research task is disabled')


def backend_listener():
    # Refuse a standalone script holding unrelated copies of threading.Lock.
    listeners={c.pid for c in psutil.net_connections(kind='tcp') if c.status=='LISTEN' and c.laddr.port==8000}
    if listeners!={os.getpid()}:
        raise PermissionError('Research execution requires one verified backend8000 worker')


def artifact_path(name):
    from app.infrastructure.config import EMBEDDING_MODEL_DIR,FASHIONPEDIA_ATTRIBUTE_HEAD_PATH
    if name.startswith('@embedding/'):
        return EMBEDDING_MODEL_DIR/name.split('/',1)[1]
    if name=='@fashionpedia_head':return FASHIONPEDIA_ATTRIBUTE_HEAD_PATH
    return BACKEND/name


def effective_configuration():
    from app.infrastructure import config
    packages={}
    for name in ('torch','ultralytics','transformers','opencv-python','numpy','psutil','pillow'):
        try:packages[name]=package_version(name)
        except PackageNotFoundError:packages[name]=None
    return dict(ai_mode=os.getenv('SMART_WARDROBE_AI_MODE','production'),
        embedding_enabled=config.EMBEDDING_ENABLED,embedding_device=config.EMBEDDING_DEVICE,
        embedding_dir=str(config.EMBEDDING_MODEL_DIR.resolve()),fashionpedia_enabled=config.FASHIONPEDIA_ATTRIBUTES_ENABLED,
        fashionpedia_head=str(config.FASHIONPEDIA_ATTRIBUTE_HEAD_PATH.resolve()),
        cuda_visible_devices=os.getenv('CUDA_VISIBLE_DEVICES'),omp_num_threads=os.getenv('OMP_NUM_THREADS'),
        python=sys.version,python_executable=sys.executable,packages=packages,
        working_directory=str(Path.cwd().resolve()),data_directory=str(config.DATA_DIR.resolve()),database=str(config.DATABASE_PATH.resolve()))


def recovery_sample():
    row=budgets.memory_budget()
    with WindowsProbe() as probe:row['gpu_free_mib']=probe.free_vram()
    return row


def artifacts():
    names=[*source_hashes(), 'app/application/outfit_review/guard.py',
        'app/application/outfit_review/readiness_windows.py','app/application/outfit_review/preload_policy.py',
        'app/application/outfit_review/gpu_activity.ps1',
        'app/application/outfit_review/windows_job.py','app/development/outfit_review_pilot/student1_runtime.py',
        'app/development/student1_desktop_experiment.py','app/api/student1_desktop_experiment_routes.py',
        'app/infrastructure/ai/gpu_runtime.py','app/infrastructure/workflow_runtime.py',
        'app/main.py','app/api/garment_processing_routes.py','app/api/visualisation_routes.py',
        'app/application/visualisation/group_visualisation_service.py',
        'app/application/visualisation/outfit_visualisation_service.py',
        'app/infrastructure/ai/garment_segmentation_adapter.py','app/infrastructure/ai/vtoff_adapter.py',
        'models/cv/best.pt','.env']
    names+=['@embedding/config.json','@embedding/preprocessor_config.json','@embedding/model.safetensors','@fashionpedia_head']
    result={}
    for name in sorted(set(names)):
        path=artifact_path(name)
        if name.startswith('@') and not path.is_file():result[name]=None
        else:
            with path.open('rb') as stream:result[name]=file_digest(stream,'sha256').hexdigest()
    result['@effective_configuration']=digest(effective_configuration())
    return result


def graphics_frame(frame,valid,expected,instances=None):
    if not valid:raise RuntimeError('Missing or unreliable research GPU telemetry')
    if set(frame['observed_gpu_pids'])-set(expected):raise RuntimeError('Unexpected GPU process observed')
    rows=frame['samples'] if isinstance(frame['samples'],list) else [frame['samples']]
    # Native PDH and Get-Counter expose the same instance with different ASCII
    # casing. Compare only that spelling difference; retain raw names in all
    # evidence and authorization digests. Never strip/rewrite IDs or numbers.
    case_map=str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')
    approved=None if instances is None else {name.translate(case_map) for name in instances}
    for row in rows:
        name=row['instance'];match=re.fullmatch(r'pid_(\d+)_.+_engtype_(\S*)',name)
        percent=row['percent']
        if (match is None or int(match[1]) not in expected or row['status'] not in (0,1)
                or type(percent) not in (int,float) or not math.isfinite(percent) or percent<0):
            raise RuntimeError('Missing or unreliable research GPU telemetry')
        engine=match[2].lower()
        # These labels describe the approved experimental uncertainty, NOT safe
        # applications. Explicit foreign compute is never given an exception.
        if engine.startswith(('compute','cuda')):
            if percent>0:raise RuntimeError('Explicit foreign GPU compute activity')
        elif engine not in {'3d','copy','videodecode','videoencode','videoprocessing','overlay'}:
            # A valid zero is a measured inactive interval, NOT a classification
            # or a promise of harmlessness. Keep its identity in the snapshot;
            # any positive activity in this unclassified engine refuses.
            if percent!=0:raise RuntimeError('Active unclassified GPU engine; research activity cannot be verified')
        if approved is not None and name.translate(case_map) not in approved:raise RuntimeError('Unexpected GPU engine/context changed')
    return {row['instance'] for row in rows}


def preparation_resources(probe=None):
    """Read-only conditions, not loading admission or a resource reservation."""
    row=budgets.memory_budget()
    if not all(budgets.number(row.get(k)) for k in ('available_ram_gib','commit_headroom_gib','sampled_at')):
        raise RuntimeError('Invalid preparation RAM/commit telemetry')
    row.update(cpu_percent=psutil.cpu_percent(),preload_ram_sufficient=row['available_ram_gib']>=POLICY['preload_ram_gib'])
    if probe is not None:
        free=probe.free_vram()
        if type(free) is not int or free<0:raise RuntimeError('Invalid preparation VRAM telemetry')
        row.update(gpu_free_mib=free,runtime_vram_floor_met=free>=POLICY['runtime_free_vram_mib'])
    return row


def capture_snapshot():
    """One metadata window; no worker or lease. All activity is shown for approval."""
    evidence=dict(stage='backend_listener',pid=os.getpid(),started_at=time.time(),frames=[],
        model_execution=False,worker_spawned=False,lease_acquired=False)
    try:
        backend_listener();evidence['stage']='coordinator_coverage';coordinator_coverage()
        evidence['stage']='backend_identity';identity=g.discover_backend();evidence['backend']=identity
        evidence['stage']='model_worker_scan';runtime.check_model_workers()
        base={identity['pid']:identity['created'],**{int(k):v for k,v in identity['children'].items()}}
        frames=[];instances=set();evidence['stage']='monitor_initialization'
        with WindowsProbe() as probe:
            evidence['stage']='resource_telemetry';resources=[preparation_resources(probe)];evidence['resources']=resources
            time.sleep(1);evidence['stage']='gpu_discovery_sample';seed=probe.sample(set())
            evidence['discovery_frame']=seed;evidence['invalid_counters']=getattr(probe,'last_invalid',[])
            if seed.get('global_valid') is not True:raise RuntimeError('Unreliable GPU discovery frame')
            evidence['stage']='gpu_context_inventory';contexts=probe.inventory();evidence['contexts']=sorted(contexts)
            evidence['stage']='gpu_process_identity'
            expected={pid:psutil.Process(pid).create_time() for pid in contexts|set(seed['observed_gpu_pids'])|set(base)}
            evidence['identities']={str(k):v for k,v in expected.items()}
            for interval in range(5):
                evidence.update(stage='model_worker_scan',interval=interval+1)
                time.sleep(1);runtime.check_model_workers()
                evidence['stage']='backend_identity'
                if g.discover_backend()!=identity:raise RuntimeError('Backend identity changed during preparation')
                evidence['stage']='gpu_context_inventory'
                current_contexts=probe.inventory()
                if current_contexts!=contexts:
                    evidence['actual_contexts']=sorted(current_contexts)
                    evidence['added_contexts']=sorted(current_contexts-contexts)
                    evidence['removed_contexts']=sorted(contexts-current_contexts)
                    raise RuntimeError('GPU context inventory changed during preparation')
                evidence['stage']='gpu_process_identity'
                for pid,created in expected.items():
                    if psutil.Process(pid).create_time()!=created:raise RuntimeError('GPU process birth changed')
                evidence['stage']='gpu_activity_sample';frame=probe.sample(set(expected))
                evidence['frames'].append(frame);evidence['invalid_counters']=getattr(probe,'last_invalid',[])
                evidence['stage']='gpu_activity_validation';valid,_=g.measured_activity(frame,set(expected),time.time())
                if frames and not .5<=frame['time']-frames[-1]['time']<=g.STALE:
                    raise RuntimeError('Missing or repeated research telemetry interval')
                evidence['stage']='gpu_engine_policy';instances|=graphics_frame(frame,valid,expected);frames.append(frame)
                evidence['stage']='student1_job_scan';counts=g.job_counts();evidence['jobs']=counts
                if any(counts.values()):raise RuntimeError('Active Student 1/VTON work')
                evidence['stage']='resource_telemetry';resources.append(preparation_resources(probe))
        return dict(backend=identity,identities={str(k):v for k,v in expected.items()},contexts=sorted(contexts),
            instances=sorted(instances),frames=frames,resources=resources,loading_admission_performed=False,prepared_at=time.time())
    except Exception as exc:
        exc.preparation_diagnostics=g.diagnostic_copy(evidence)
        raise


class Store:
    def __init__(self,root,clock=time.time):
        self.root=Path(root);self.clock=clock;self.lock=RLock();self.active=None;self.snapshot=None

    def save(self,name,value):
        self.root.mkdir(parents=True,exist_ok=True)
        with (self.root/name).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2,allow_nan=False)

    def plan(self,owner):
        plan=self.owner_plan(owner)
        if plan['artifacts']!=artifacts() or plan['artifacts']['models/cv/best.pt']!=WEIGHTS_SHA:
            raise ValueError('Frozen research source/model/configuration differs')
        return plan

    def owner_plan(self,owner):
        require_enabled()
        plan=json.loads((self.root/'PLAN.json').read_text(encoding='utf-8'))
        if plan['owner_sha256']!=sha256(owner.encode()).hexdigest():raise PermissionError('Private research source owner differs')
        if plan['version']!=VERSION or plan['policy']!=POLICY or plan['source']!=SOURCE:
            raise ValueError('Frozen research source/model/configuration differs')
        if not isinstance(plan['experiment_id'],str) or not plan['experiment_id'].isalnum():raise ValueError('Invalid frozen experiment ID')
        return plan

    def source(self,owner):
        self.plan(owner);png=(self.root/'source.png').read_bytes()
        if sha256(png).hexdigest()!=SOURCE['stored_png_sha256']:raise ValueError('Frozen photograph differs')
        return png

    def restore_source(self,owner,payload,permission):
        self.plan(owner)
        if permission is not True or sha256(payload).hexdigest()!=SOURCE['original_sha256']:
            raise ValueError('Only the exact authorized original research photograph is accepted')
        from app.application.outfit_review.images import prepare_image
        identity,png=prepare_image(payload)
        if (identity.oriented_pixels_sha256!=SOURCE['pixels_sha256'] or sha256(png).hexdigest()!=SOURCE['stored_png_sha256']
                or (identity.width,identity.height)!=(SOURCE['width'],SOURCE['height'])):raise ValueError('Research image identity differs')
        with self.lock:
            if (self.root/'AUTHORIZATION.json').exists():raise ValueError('Authorized source is immutable')
            path=self.root/'source.png'
            if path.exists():
                if path.read_bytes()!=png:raise ValueError('Existing research source differs')
            else:
                with path.open('xb') as f:f.write(png)
        return dict(source_ready=True,model_execution=False)

    def prepare(self,owner):
        with self.lock:
            # A failed refresh must not leave an earlier snapshot authorizable.
            self.snapshot=None
            stage='frozen_plan_identity'
            try:
                plan=self.plan(owner);stage='frozen_photo_identity';self.source(owner)
                stage='one_use_state'
                if (self.root/'AUTHORIZATION.json').exists() or (self.root/'USE.json').exists():raise ValueError('Frozen experiment already authorized or consumed')
                stage='metadata_snapshot';snapshot=capture_snapshot()
                self.snapshot=snapshot
                return dict(experiment_id=plan['experiment_id'],plan_sha256=digest(plan),snapshot_sha256=digest(snapshot),
                    activity=snapshot,requires_explicit_nonzero_activity_approval=True,authorized=False)
            except Exception as exc:
                evidence=getattr(exc,'preparation_diagnostics',dict(stage=stage))
                if not evidence.get('resources'):
                    try:evidence['resources']=[preparation_resources()]
                    except Exception as resource_error:evidence['resource_error']=dict(type=type(resource_error).__name__,message=str(resource_error))
                location=traceback.extract_tb(exc.__traceback__)[-1]
                record=dict(time=self.clock(),model_execution=False,worker_spawned=False,authorized=False,
                    exception_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()[-16384:],
                    failing_function=location.name,failing_file=location.filename,failing_line=location.lineno,
                    diagnostics=g.diagnostic_copy(evidence))
                name='PREPARATION_FAILURE_'+secrets.token_hex(12)+'.json'
                try:self.save(name,record)
                except OSError:_LOG.exception('Private preparation diagnostic could not be saved')
                _LOG.error('Private research preparation failed: stage=%s diagnostic=%s',evidence['stage'],name,exc_info=True)
                raise

    def authorize(self,owner,plan_sha,snapshot_sha,consent):
        with self.lock:
            plan=self.plan(owner);snapshot=self.snapshot
            if not all(consent.get(k) is True for k in CONSENT_FIELDS):
                raise PermissionError('Separate explicit research execution and coexistence approval required')
            if (not snapshot or digest(plan)!=plan_sha or digest(snapshot)!=snapshot_sha
                    or not 0<=self.clock()-snapshot['prepared_at']<=30):raise ValueError('Missing, wrong or stale preparation binding')
            backend_listener();self.source(owner)
            token=secrets.token_hex(32);now=self.clock()
            record=dict(experiment_id=plan['experiment_id'],plan_sha256=plan_sha,snapshot_sha256=snapshot_sha,
                snapshot=snapshot,owner_sha256=plan['owner_sha256'],token_sha256=sha256(token.encode()).hexdigest(),
                issued_at=now,expires_at=now+300,maximum_calls=1,retries=0,consent=consent)
            if (self.root/'USE.json').exists():raise ValueError('Experiment consumed')
            self.save('AUTHORIZATION.json',record)
            return dict(experiment_id=plan['experiment_id'],token=token,expires_at=record['expires_at'],maximum_calls=1)

    def take(self,owner,experiment,token):
        global _ACTIVE
        with self.lock:
            plan=self.owner_plan(owner)
            # A refused invocation by this owner burns the authorization too.
            self.save('USE.json',dict(time=self.clock(),experiment_id=experiment))
            if experiment!=plan['experiment_id']:raise ValueError('Wrong experiment identity; consumed')
            plan=self.plan(owner)
            auth=json.loads((self.root/'AUTHORIZATION.json').read_text())
            if (sha256(token.encode()).hexdigest()!=auth['token_sha256'] or auth['plan_sha256']!=digest(plan)
                    or auth['snapshot_sha256']!=digest(auth['snapshot']) or auth['maximum_calls']!=1
                    or type(auth['maximum_calls']) is not int or auth['experiment_id']!=experiment
                    or not all(auth['consent'].get(k) is True for k in CONSENT_FIELDS)
                    or auth['owner_sha256']!=plan['owner_sha256'] or not auth['issued_at']<=self.clock()<auth['expires_at']
                    or not 0<auth['expires_at']-auth['issued_at']<=900):raise PermissionError('Research approval invalid or expired; consumed')
            backend_listener();coordinator_coverage();self.source(owner)
            session=RunSession(_SEAL,self,owner,plan,auth)
            with _COORDINATOR:
                if _ACTIVE is not None or _IN_FLIGHT or any(g.job_counts().values()):
                    raise RuntimeError('Concurrent model setup/job cannot be excluded; consumed')
                self.active=session;_ACTIVE=session
            return session

    def start(self,owner,experiment,token):
        try:session=self.take(owner,experiment,token)
        except Exception:
            # Persist a refusal only when an owned attempt marker was created.
            if (self.root/'USE.json').exists() and not (self.root/'OUTCOME.json').exists() and self.active is None:
                self.save('OUTCOME.json',dict(state='refused',model_execution=False))
            raise
        try:Thread(target=self.execute,args=(session,),daemon=True,name='student1-private-research').start()
        except Exception:
            self.release(session)
            self.save('OUTCOME.json',dict(state='failed',reason='Private task could not start',model_execution=False))
            raise
        return dict(experiment_id=experiment,state='pending',maximum_calls=1)

    def execute(self,session):
        with self.lock:
            if self.active is not session or session.seal is not _SEAL:raise PermissionError('Research session is not active')
            try:self.save('EXECUTION.json',dict(experiment_id=session.plan['experiment_id'],pid=os.getpid(),time=self.clock()))
            except FileExistsError:raise ValueError('Duplicate execution refused') from None
            except Exception:
                self.release(session);raise
        result=None;error=None
        try:
            session.live()
            png=self.source(session.owner)
            binding=dict(owner_sha256=session.plan['owner_sha256'],photo_id=session.plan['experiment_id'],
                stored_png_sha256=SOURCE['stored_png_sha256'],pixels_sha256=SOURCE['pixels_sha256'],model_sha256=WEIGHTS_SHA)
            # Existing runner acquires THIS backend's LOCAL_LOCK, _GPU_LOCK and
            # shared evaluation lease. It invokes the unchanged full worker.
            result=runtime.Student1Extractor(experiment=session)(png,binding,lambda _:None)
            self.save('CAPTURE.json',result['capture']);self.save('METRICS.json',result['metrics'])
            if session.guard is not None and session.guard.unsafe:
                raise RuntimeError('Research safety stop was retained; output is not accepted')
        except Exception as exc:
            error=exc
            self.save('FAILURE.json',dict(type=type(exc).__name__,message=str(exc),
                traceback=traceback.format_exc()[-16384:],activity_failure=session.activity_failure,
                diagnostics=g.diagnostic_copy(getattr(exc,'extraction_diagnostics',None))))
        finally:
            try:
                cleanup=session.cleanup_state()
                state='cancelled' if session.cancelled.is_set() else 'failed' if error or not cleanup['verified'] else 'completed'
                with self.lock:self.save('OUTCOME.json',dict(state=state,experiment_id=session.plan['experiment_id'],
                    cleanup=cleanup,full_pipeline_returned=result is not None,production_activation=False))
            finally:self.release(session)

    def release(self,session):
        global _ACTIVE
        with _COORDINATOR:
            if _ACTIVE is session:_ACTIVE=None
            if self.active is session:self.active=None

    def status(self,owner,experiment):
        plan=self.owner_plan(owner)
        if experiment!=plan['experiment_id']:raise ValueError('Wrong experiment')
        if (self.root/'OUTCOME.json').is_file():return json.loads((self.root/'OUTCOME.json').read_text())
        return dict(experiment_id=experiment,state='running' if self.active else 'interrupted' if (self.root/'USE.json').exists() else 'not_started')

    def cancel(self,owner,experiment,token):
        self.owner_plan(owner)
        with self.lock:
            auth=json.loads((self.root/'AUTHORIZATION.json').read_text())
            if auth['experiment_id']!=experiment or sha256(token.encode()).hexdigest()!=auth['token_sha256']:
                raise PermissionError('Cancellation ownership differs')
            if self.active is None:return self.status(owner,experiment)
            self.active.cancelled.set()
            if self.active.guard is not None:self.active.guard.abort('Private research cancelled by owner')
            return dict(state='cancelling',experiment_id=experiment)


class RunSession:
    VERSION=VERSION
    def __init__(self,seal,store,owner,plan,auth):
        if seal is not _SEAL:raise PermissionError('Server-owned consumed authorization required')
        self.seal=seal;self.store=store;self.owner=owner;self.plan=plan;self.auth=auth;self.pid=os.getpid()
        self.guard=None;self.cancelled=Event();self.valid_intervals=0;self.last_frame=None;self.last_check=0
        self.activity_failure=None
        self.probe=None;self.probe_started=0;self.last_owned_frame=0
        self.observed={};self.started=time.monotonic();self.closed=False
        self.stamps={name:artifact_path(name).stat() if artifact_path(name).is_file() else None
            for name in plan['artifacts'] if name!='@effective_configuration'}

    def verify_gate(self,identity):
        from app.application.outfit_review.runtime import LOCAL_LOCK
        from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
        require_enabled();backend_listener();coordinator_coverage()
        if (self.seal is not _SEAL or self.store.active is not self or _ACTIVE is not self or os.getpid()!=self.pid
                or not LOCAL_LOCK.locked() or not _GPU_LOCK.locked()
                or identity!=self.auth['snapshot']['backend']):raise PermissionError('Actual backend research coordination/identity not established')
        lease=Path(runtime.gettempdir())/'SmartWardrobe/qwen35-evaluation.lock'
        record=json.loads(lease.read_text())
        if record.get('pid')!=self.pid:raise PermissionError('Shared lease is not owned by this backend')
        self.live()

    def live(self):
        require_enabled()
        if self.cancelled.is_set():raise RuntimeError('Private research cancelled')
        if not self.auth['issued_at']<=self.store.clock()<self.auth['expires_at']:raise RuntimeError('Research authorization expired')
        if self.store.active is not self or _ACTIVE is not self or os.getpid()!=self.pid:raise RuntimeError('Research owner process changed')

    def attach(self,guard):
        self.guard=guard

    def activity_identities(self,identity,external):
        snapshot=self.auth['snapshot'];expected={int(k):v for k,v in snapshot['identities'].items()}
        base={identity['pid'],*[int(k) for k in identity['children']]}
        wanted={pid:expected[pid] for pid in snapshot['contexts'] if pid not in base}
        if external!=wanted:raise RuntimeError('Approved GPU context identities differ')
        return {pid:created for pid,created in expected.items() if pid not in base}

    def activity(self,guard,frame,valid):
        try:
            self.live();snapshot=self.auth['snapshot']
            if g.discover_backend()['pid']!=self.pid:raise RuntimeError('Backend owner identity differs')
            expected={int(k):v for k,v in snapshot['identities'].items()}
            # Complete global observation also sees the newly owned model. It is
            # not foreign; membership/birth/ancestry must independently prove it.
            for pid in set(frame['observed_gpu_pids'])-set(expected):
                if not runtime.verified_owned(guard.monitor_job,pid,psutil.Process(pid).create_time()):
                    raise RuntimeError('Unexpected unowned GPU process')
            filtered=dict(frame,observed_gpu_pids=[p for p in frame['observed_gpu_pids'] if p in expected])
            graphics_frame(filtered,valid,expected,set(snapshot['instances']))
            stamp=frame['time']
            if self.last_frame is not None and not .5<=stamp-self.last_frame<=g.STALE:
                raise RuntimeError('Missing or repeated research telemetry interval')
            self.last_frame=stamp;self.valid_intervals+=1
            return None
        except Exception as exc:
            if self.activity_failure is None:
                self.activity_failure=dict(type=type(exc).__name__,message=str(exc),
                    traceback=traceback.format_exc()[-16384:])
            self.valid_intervals=0;return str(exc)

    def check(self,guard):
        self.live()
        if time.monotonic()-self.last_check<.5:return
        with guard.lock:
            backend_listener();coordinator_coverage()
            active_worker=guard.proc is not None and guard.proc.poll() is None
            runtime.check_model_workers(guard.proc.pid if active_worker else None,owned_job=guard.monitor_job if active_worker else None)
            if ('@effective_configuration' in self.plan['artifacts'] and
                digest(effective_configuration())!=self.plan['artifacts']['@effective_configuration']):raise RuntimeError('Effective model configuration changed')
            for name,old in self.stamps.items():
                path=artifact_path(name);now=path.stat() if path.is_file() else None
                if ((now is None)!=(old is None) or (now is not None and
                    (now.st_size,now.st_mtime_ns,now.st_ino)!=(old.st_size,old.st_mtime_ns,old.st_ino))):raise RuntimeError('Frozen research artifact changed')
            if any(g.job_counts().values()):raise RuntimeError('Active Student 1/VTON work')
            if self.probe is None:
                self.probe=WindowsProbe().__enter__();self.probe_started=time.monotonic()
            snapshot=self.auth['snapshot'];base=set(snapshot['contexts']);current=self.probe.inventory()
            for pid in current-base:
                if not runtime.verified_owned(guard.monitor_job,pid,psutil.Process(pid).create_time()):raise RuntimeError('Unexpected GPU context inventory')
            if not base<=current:raise RuntimeError('Approved GPU context inventory changed')
            for pid,created in snapshot['identities'].items():
                if psutil.Process(int(pid)).create_time()!=created:raise RuntimeError('Approved GPU process identity changed')
            guard.verify_processes()
            self.last_check=time.monotonic()

    def sample(self,guard):
        if guard.stop.is_set():return  # Intentional helper cleanup is not a new admission sample.
        self.check(guard);row=budgets.memory_budget()
        if not all(budgets.number(row.get(k)) for k in ('available_ram_gib','commit_headroom_gib','sampled_at')):
            raise RuntimeError('Invalid research RAM/commit telemetry')
        row.update(time=time.time(),cpu_percent=psutil.cpu_percent(),gpu_free_mib=guard.free_gpu,workers=[])
        for proc in [guard.gpu,guard.activity_proc,guard.proc]:
          if proc is not None and proc.poll() is None:
            root=psutil.Process(proc.pid)
            for task in [root,*root.children(recursive=True)]:
                created=task.create_time()
                if not runtime.verified_owned(guard.monitor_job,task.pid,created):raise RuntimeError('Unverified research worker')
                memory=task.memory_info();self.observed[task.pid]=created
                row['workers'].append(dict(pid=task.pid,created=created,rss=memory.rss,private_bytes=getattr(memory,'private',None),cpu_times=list(task.cpu_times())))
        with (guard.folder/'DESKTOP_RESOURCES.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
        now=time.monotonic()
        if now-max(self.probe_started,self.last_owned_frame)>=1:
            approved={int(k) for k in self.auth['snapshot']['identities']}
            targets=approved|{p['pid'] for p in row['workers']}
            frame=self.probe.sample(targets);valid,_=g.measured_activity(frame,targets,time.time())
            if not valid:raise RuntimeError('Detailed owned/external GPU telemetry invalid')
            for pid in set(frame['observed_gpu_pids'])-targets:
                if not runtime.verified_owned(guard.monitor_job,pid,psutil.Process(pid).create_time()):raise RuntimeError('Unexpected GPU process in detailed monitor')
            external=dict(frame,observed_gpu_pids=[p for p in frame['observed_gpu_pids'] if p in approved],
                samples=[s for s in frame['samples'] if int(s['instance'].split('_')[1]) in approved])
            graphics_frame(external,valid,approved,set(self.auth['snapshot']['instances']))
            with (guard.folder/'OWNED_ENGINES.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(frame,allow_nan=False)+'\n')
            self.last_owned_frame=now  # Observation only; does not increment admission intervals.

    def retain(self,guard):
        if self.probe is not None:self.probe.__exit__(None,None,None);self.probe=None
        destination=self.store.root/'evidence';destination.mkdir(exist_ok=False)
        total=0
        for path in guard.folder.iterdir():
            if path.is_file() and path.name!='request.json':
                total+=path.stat().st_size
                if total>80*1024**2:raise RuntimeError('Research evidence output limit')
                shutil.copy2(path,destination/path.name)
        self.store.save('GUARD.json',guard.diagnostics());self.closed=True

    def cleanup_state(self):
        alive=[];uncertain=[]
        for pid,created in self.observed.items():
            try:
                task=psutil.Process(pid)
                if task.create_time()==created:
                    try:task.wait(timeout=2)
                    except psutil.TimeoutExpired:alive.append(pid)
            except psutil.NoSuchProcess:pass
            except psutil.Error:uncertain.append(pid)
        from app.application.outfit_review.runtime import LOCAL_LOCK
        from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
        lease=Path(runtime.gettempdir())/'SmartWardrobe/qwen35-evaluation.lock'
        try:recovery=recovery_sample()
        except Exception:recovery=None
        recovered=(isinstance(recovery,dict) and all(budgets.number(recovery.get(k)) for k in ('available_ram_gib','commit_headroom_gib'))
            and recovery['available_ram_gib']>=2 and type(recovery.get('gpu_free_mib')) is int and recovery['gpu_free_mib']>=512)
        return dict(verified=recovered and not alive and not uncertain and not LOCAL_LOCK.locked() and not _GPU_LOCK.locked() and not lease.exists(),
            remaining_owned=alive,unverifiable=uncertain,local_lock_held=LOCAL_LOCK.locked(),gpu_lock_held=_GPU_LOCK.locked(),lease_exists=lease.exists(),
            post_cleanup_resources=recovery,post_cleanup_telemetry_available=recovery is not None)
