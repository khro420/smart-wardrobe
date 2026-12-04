"""Normal review execution: one authenticated photo, one supervised Student 1 run.

No research authorization/store or wardrobe writer. The existing extractor owns
the real locks/lease/worker; this supplies its explicit desktop activity scope.
"""
from pathlib import Path
import json
import os
import shutil
import time
import traceback
from hashlib import sha256
from threading import Event,RLock

import psutil

from . import guard as g
from .readiness_windows import WindowsProbe
from app.development.outfit_review_pilot import student1_runtime as runtime

PROFILE='monitored_desktop_v1'
ENVIRONMENT='SMART_WARDROBE_OUTFIT_REVIEW_ADMISSION'
_RUNS={}
_RUNS_LOCK=RLock()
_SNAPSHOT_ATTEMPTS=3


def enabled():
    return (os.getenv('SMART_WARDROBE_ENVIRONMENT','').lower()=='development'
        and os.getenv(ENVIRONMENT)==PROFILE)


def _capture_review_snapshot():
    """Restart the complete preflight if a sampled GPU PID exits mid-scan.

    Every retry obtains five new activity intervals and rechecks ownership,
    resources and jobs. No retry occurs after model execution has started.
    """
    from app.development import student1_desktop_experiment as shared
    for attempt in range(_SNAPSHOT_ATTEMPTS):
        try:
            return shared.capture_snapshot()
        except psutil.NoSuchProcess as error:
            details=getattr(error,'preparation_diagnostics',{})
            if details.get('stage')!='gpu_process_identity' or attempt+1==_SNAPSHOT_ATTEMPTS:
                raise
    raise RuntimeError('Review GPU snapshot unavailable')


class ReviewRun:
    VERSION='student1-review-desktop-1.0.0'

    def __init__(self,binding,destination):
        from app.development import student1_desktop_experiment as shared
        if not enabled():raise PermissionError('Monitored desktop review is disabled')
        if binding.get('model_sha256')!=runtime.WEIGHTS_SHA:raise ValueError('Review model identity differs')
        self.request=shared.CURRENT_GPU_REQUEST.get()
        self.binding=dict(binding);self.destination=Path(destination);self.cancelled=Event();self.guard=None
        self.key=str(self.destination.resolve())
        with shared._COORDINATOR:
            if self.request is None or shared._ACTIVE is not None or shared._IN_FLIGHT!=1:
                raise RuntimeError('Concurrent model setup cannot be excluded')
            shared._ACTIVE=self
        try:
            with _RUNS_LOCK:_RUNS[self.key]=self
            self.snapshot=_capture_review_snapshot()  # Metadata only, under real runner coordination.
            if self.is_cancelled():raise RuntimeError('User cancelled review extraction')
        except BaseException:self.release();raise
        self.pid=os.getpid();self.guard=None;self.probe=None;self.last_check=0
        self.last_frame=None;self.valid_intervals=0;self.activity_failure=None
        self.monitoring_failure=None

    def verify_gate(self,identity):
        from .runtime import LOCAL_LOCK
        from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
        from app.development.student1_desktop_experiment import backend_listener,coordinator_coverage
        from app.development import student1_desktop_experiment as shared
        backend_listener();coordinator_coverage()
        if self.is_cancelled():raise RuntimeError('User cancelled review extraction')
        lease=Path(runtime.gettempdir())/'SmartWardrobe/qwen35-evaluation.lock'
        if (not enabled() or os.getpid()!=self.pid or identity!=self.snapshot['backend'] or shared._ACTIVE is not self
                or shared.CURRENT_GPU_REQUEST.get() is not self.request
                or not LOCAL_LOCK.locked() or not _GPU_LOCK.locked()
                or json.loads(lease.read_text()).get('pid')!=self.pid):
            raise PermissionError('Actual review coordination or identity cannot be established')

    def attach(self,guard):self.guard=guard

    def is_cancelled(self):return self.cancelled.is_set() or (self.destination.parent/'cancel-request.json').exists()

    def activity_identities(self,identity,external):
        expected={int(k):v for k,v in self.snapshot['identities'].items()}
        base={identity['pid'],*[int(k) for k in identity['children']]}
        wanted={pid:expected[pid] for pid in self.snapshot['contexts'] if pid not in base}
        if external!=wanted:raise RuntimeError('Review context identity changed during preparation')
        return {pid:created for pid,created in expected.items() if pid not in base}

    def activity(self,guard,frame,valid):
        from app.development.student1_desktop_experiment import graphics_frame
        try:
            expected={int(k):v for k,v in self.snapshot['identities'].items()}
            for pid in set(frame['observed_gpu_pids'])-set(expected):
                if not runtime.verified_owned(guard.monitor_job,pid,psutil.Process(pid).create_time()):
                    raise RuntimeError('Unexpected unowned GPU process')
            filtered=dict(frame,observed_gpu_pids=[pid for pid in frame['observed_gpu_pids'] if pid in expected])
            graphics_frame(filtered,valid,expected,set(self.snapshot['instances']))
            stamp=frame['time']
            if self.last_frame is not None and not .5<=stamp-self.last_frame<=g.STALE:
                raise RuntimeError('Missing or repeated review telemetry interval')
            self.last_frame=stamp;self.valid_intervals+=1
        except Exception as exc:
            self.valid_intervals=0
            if self.activity_failure is None:self.activity_failure=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()[-16384:])
            return str(exc)

    def check(self,guard):
        from app.development import student1_desktop_experiment as shared
        if self.is_cancelled():raise RuntimeError('User cancelled review extraction')
        if not enabled() or os.getpid()!=self.pid or shared._ACTIVE is not self:raise RuntimeError('Review execution identity changed')
        if time.monotonic()-self.last_check<.5:return
        from app.development.student1_desktop_experiment import backend_listener,coordinator_coverage
        stage='coordinator_identity';contexts=set(self.snapshot['contexts']);now=None;proofs=[]
        try:
            # Process enumeration can take seconds on a busy Windows desktop.
            # Do not hold the activity-reader lock while enumerating: a delayed
            # GPU sample must still meet the unchanged freshness requirement.
            with guard.lock:
                if guard.stop.is_set() or guard.unsafe:return
                worker=guard.proc
                active=worker is not None and worker.poll() is None
            stage='model_worker_scan'
            runtime.check_model_workers(worker.pid if active else None,owned_job=guard.monitor_job if active else None)
            with guard.lock:
                if guard.stop.is_set() or guard.unsafe:return
                if guard.proc is not worker or (worker is not None and (worker.poll() is None)!=active):
                    raise RuntimeError('Worker state changed during model-worker scan')
                stage='coordinator_identity'
                backend_listener();coordinator_coverage()
                stage='student1_job_scan'
                if any(g.job_counts().values()):raise RuntimeError('Active Student 1/VTON job')
                stage='gpu_context_inventory'
                if self.probe is None:self.probe=WindowsProbe().__enter__()
                now=self.probe.inventory()
                if not contexts<=now:raise RuntimeError('Review GPU context inventory changed')
                stage='new_context_ownership'
                for pid in sorted(now-contexts):
                    row=dict(pid=pid,initially_monitored=str(pid) in self.snapshot['identities']);proofs.append(row)
                    task=psutil.Process(pid);row['created']=task.create_time()
                    # Ancillary private attribution must not replace or relax
                    # the independent native birth/job/ancestry proof below.
                    try:row.update(name=task.name(),exe=task.exe(),parent_pid=task.ppid(),command=task.cmdline())
                    except (psutil.Error,AttributeError) as error:row['attribution_unavailable']=type(error).__name__
                    row['owned']=runtime.verified_owned(guard.monitor_job,pid,row['created'])
                    if not row['owned']:raise RuntimeError('Unexpected GPU context inventory')
                stage='bound_process_births'
                for pid,created in self.snapshot['identities'].items():
                    if psutil.Process(int(pid)).create_time()!=created:raise RuntimeError('Review GPU process birth changed')
                stage='backend_process_tree'
                guard.verify_processes();self.last_check=time.monotonic()
        except Exception as exc:
            if self.monitoring_failure is None:
                self.monitoring_failure=g.diagnostic_copy(dict(time=time.time(),stage=stage,
                    exception=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()[-16384:],
                    expected_contexts=sorted(contexts),actual_contexts=None if now is None else sorted(now),
                    ownership_checks=proofs,initial_identities=self.snapshot['identities'],backend=self.snapshot['backend'],
                    owned_job_roots=dict(getattr(guard.monitor_job,'_roots',{})),
                    worker_pid=None if guard.proc is None else guard.proc.pid,helpers=guard.helper_status()))
            raise

    def sample(self,guard):
        if not guard.stop.is_set():self.check(guard)

    def release(self):
        from app.development import student1_desktop_experiment as shared
        with shared._COORDINATOR:
            if shared._ACTIVE is self:shared._ACTIVE=None
        with _RUNS_LOCK:
            if _RUNS.get(self.key) is self:_RUNS.pop(self.key)

    def retain(self,guard):
        if self.probe is not None:self.probe.__exit__(None,None,None);self.probe=None
        self.destination.mkdir(exist_ok=False,parents=True)
        # Retain private telemetry, not duplicate temporary photographs/masks.
        total=0
        for path in guard.folder.iterdir():
            if path.is_file() and path.suffix in ('.log','.jsonl','.csv'):
                total+=path.stat().st_size
                if total>80*1024**2:raise RuntimeError('Review diagnostic output limit')
                shutil.copy2(path,self.destination/path.name)
        with (self.destination/'guard.json').open('x') as stream:
            json.dump(dict(guard=guard.diagnostics(),activity_failure=self.activity_failure,
                monitoring_failure=self.monitoring_failure),stream,allow_nan=False)
        # Preserve a published worker result for private investigation even if
        # the handoff fails. These files never feed status/proposals/confirmation.
        # Their exact hashes are registered for normal photo-TTL cleanup.
        capture=guard.folder/'capture.json'
        if capture.is_file() and capture.stat().st_size<=1024**2:
            (self.destination/'unverified-capture.json').write_bytes(capture.read_bytes())
            files=[];size=0
            try:
                for index in range(24):
                    for kind in ('mask_png','crop_png'):
                        source=guard.folder/f'{index}-{kind}.png'
                        if not source.is_file():continue
                        count=source.stat().st_size;size+=count
                        if count>20*1024**2 or size>64*1024**2:raise RuntimeError('Unverified review media limit')
                        data=source.read_bytes();(self.destination/source.name).write_bytes(data)
                        files.append(dict(name=source.name,sha256=sha256(data).hexdigest()))
            finally:
                from app.development.outfit_review_pilot.analysis import packed
                value=dict(version='unverified-worker-media-1.0.0',files=files)
                (self.destination/'unverified-media.json').write_text(json.dumps(packed(value)))

    def retain_final_stage(self,folder):
        source=Path(folder)/'execution-stage.jsonl'
        if source.is_file():
            if source.stat().st_size>16384:raise RuntimeError('Oversized worker stage log')
            with (self.destination/'execution-stage-final.jsonl').open('xb') as stream:stream.write(source.read_bytes())


def cancel(destination):
    with _RUNS_LOCK:run=_RUNS.get(str(Path(destination).resolve()))
    if run is None:return dict(state='not_running',automatic_retry=False)
    run.cancelled.set()
    if run.guard is not None:run.guard.abort('User cancelled review extraction')
    return dict(state='cancelling',automatic_retry=False)


def readiness():
    """Same metadata policy as execution, without a photo/lease/worker/reservation."""
    from .readiness import CHECK_LOCK,coordination
    result=dict(version='student1-review-readiness-1.0.0',activity_policy=PROFILE,status='unable_to_verify',ready=False,
        checked_at=time.time(),informational_only=True,resources_reserved=False,attempt_consumed=False,extraction_rechecks=True,
        checks=dict(ram=dict(met=None,available_gib=None,required_gib=8),gpu_memory=dict(met=None,free_mib=None,required_mib=512),
            jobs=dict(met=None,active_count=None),coordination=dict(met=None),quiet_gpu=dict(met=None,consecutive=0,required=5)),
        diagnostics=dict(contributors=[]))
    if not CHECK_LOCK.acquire(blocking=False):return result
    try:
        snapshot=_capture_review_snapshot();resources=snapshot['resources'][-1];counts=g.job_counts();busy=coordination()
        checks=result['checks'];checks['ram'].update(met=resources['available_ram_gib']>=8,available_gib=round(resources['available_ram_gib'],2))
        checks['gpu_memory'].update(met=resources['gpu_free_mib']>=512,free_mib=resources['gpu_free_mib'])
        checks['jobs'].update(met=not any(counts.values()),active_count=sum(counts.values()));checks['coordination']['met']=not busy
        checks['quiet_gpu'].update(met=True,consecutive=len(snapshot['frames']))
        status=('conflicting_processing' if busy or any(counts.values()) else 'insufficient_ram' if not checks['ram']['met']
            else 'insufficient_vram' if not checks['gpu_memory']['met'] else 'ready')
        result.update(status=status,ready=status=='ready')
    except runtime.ModelWorkerConflict:result['status']='conflicting_processing'
    except RuntimeError as exc:
        if 'compute activity' in str(exc) or 'Active unclassified' in str(exc):result['status']='gpu_activity'
    except Exception:pass  # Unknown identity/telemetry always remains unverified.
    finally:CHECK_LOCK.release();result['checked_at']=time.time()
    return result
