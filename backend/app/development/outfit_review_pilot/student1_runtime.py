"""Short-lived configured Student 1 extraction using existing locks, Guard and Windows OwnedJob."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir
import time
from uuid import uuid4

from .student1_worker import WEIGHTS_SHA,source_hashes
from .student1_evidence import digest
from .student1_transfer import reconstruct

BACKEND = Path(__file__).resolve().parents[3]
MODEL = BACKEND/'models/cv/best.pt'


def available():
    return os.name == 'nt' and MODEL.is_file()


@contextmanager
def execution_lease():
    # Same lease as the separately authorized offline Qwen35 tests. Never remove
    # an existing/stale lease. In-app Qwen/Student 1 also share their own locks.
    path = Path(gettempdir())/'SmartWardrobe/qwen35-evaluation.lock'
    path.parent.mkdir(parents=True,exist_ok=True)
    identity=json.dumps(dict(pid=os.getpid(),lease_id=uuid4().hex))
    with path.open('x') as stream:
        stream.write(identity)
    try:
        yield
    finally:
        if not path.is_file() or path.read_text()!=identity:
            raise RuntimeError('Execution lease ownership changed; another lease was not removed')
        path.unlink()


class ModelWorkerConflict(RuntimeError):pass


def verified_owned(owned_job,pid,created):
    if owned_job is None:return False
    try:return owned_job.owns(pid,created)
    except Exception as error:
        raise RuntimeError('Cannot verify owned worker identity or ancestry') from error


def check_model_workers(owned_pid=None,*,owned_job=None):
    import psutil
    if owned_pid is not None and not verified_owned(owned_job,owned_pid,psutil.Process(owned_pid).create_time()):
        raise RuntimeError('Worker PID has no verified job ownership')
    for process in psutil.process_iter(['pid','name','cmdline']):
        if process.pid==os.getpid():
            continue
        try:
            name=(process.info['name'] or '').lower()
            if name in ('llama-server.exe','llama-cli.exe'):
                if owned_job is not None and verified_owned(owned_job,process.pid,process.create_time()):continue
                raise ModelWorkerConflict('Another local model worker is running')
            if name.startswith('python'):
                if process.info['cmdline'] is None:
                    raise RuntimeError('Cannot establish Python worker identity')
                command=' '.join(process.info['cmdline'] or [])
                if any(part in command for part in ('outfit_review_pilot.student1_worker','outfit_review_qwen35_adapter','run_yolo.py')):
                    if owned_job is not None and verified_owned(owned_job,process.pid,process.create_time()):continue
                    raise ModelWorkerConflict('Another extraction/evaluation worker is running')
        except (psutil.NoSuchProcess,psutil.ZombieProcess):
            continue
        except psutil.AccessDenied:
            raise RuntimeError('Cannot establish model-worker ownership') from None


def competing_workers(owned_pid=None,allowed_pids=(),*,owned_job=None,expected_external=None):
    check_model_workers(owned_pid,owned_job=owned_job)
    # WDDM lists desktop graphics applications here as C+G too. Bind their
    # identities and let the same sustained engine guard measure actual activity;
    # neither context membership nor one 0% sample proves active/idle model work.
    reading=subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],
        capture_output=True,text=True,timeout=2,check=True,creationflags=0x08000000)
    if len(reading.stdout)>65536:raise RuntimeError('Compute inventory is oversized')
    try:contexts={int(line.strip()) for line in reading.stdout.splitlines() if line.strip()}
    except ValueError:raise RuntimeError('Compute inventory cannot be measured reliably') from None
    return gpu_context_identities(contexts,allowed_pids,owned_pid,owned_job=owned_job,expected_external=expected_external)


def gpu_context_identities(contexts,allowed_pids,owned_pid=None,*,owned_job=None,expected_external=None):
    import psutil
    try:
        if owned_pid is not None and not verified_owned(owned_job,owned_pid,psutil.Process(owned_pid).create_time()):
            raise RuntimeError('Worker PID has no verified job ownership')
        identities={}
        for pid in set(contexts)-set(allowed_pids)-{os.getpid()}:
            created=psutil.Process(pid).create_time()
            # Already bound FOREIGN contexts remain foreign. They do not need
            # an owned-job exemption, which can require an unavailable native
            # handle for protected Windows desktop processes. Their exact birth
            # and context membership are still checked; callers compare the
            # returned inventory and monitor their actual engine activity.
            if expected_external is not None and pid in expected_external:
                if created!=expected_external[pid]:raise RuntimeError('External GPU process birth changed')
                identities[pid]=created
                continue
            if not verified_owned(owned_job,pid,created):identities[pid]=created
        return identities
    except psutil.Error:
        raise RuntimeError('External GPU context identity cannot be measured reliably') from None


class Student1Extractor:
    def __init__(self,*,experiment=None,review_evidence=None):
        if experiment is not None and review_evidence is not None:raise ValueError('Choose one execution scope')
        self.experiment=experiment;self.review_evidence=review_evidence

    def __call__(self, png, binding, progress):
        from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
        from app.application.outfit_review.runtime import LOCAL_LOCK
        from app.application.outfit_review.guard import Guard, discover_backend
        from app.application.outfit_review.windows_job import OwnedJob
        if not available():
            raise RuntimeError('Owned extraction requires Windows and the existing segmentation weights')
        if not LOCAL_LOCK.acquire(blocking=False):
            raise RuntimeError('Another outfit model operation is pending')
        locked=False
        stage='coordination';worker_spawned=False;model_loading_permitted=False;review=None
        try:
            locked=_GPU_LOCK.acquire(blocking=False)
            if not locked:
                raise RuntimeError('Wardrobe processing or try-on is active')
            with execution_lease(), TemporaryDirectory(prefix='aura-clothes-') as temporary:
                folder=Path(temporary)
                # No model loading until admission, ownership attachment and the
                # stdin permit. Child starts with stdlib only; model config is inherited.
                identity=discover_backend()
                monitored={identity['pid'],*[int(pid) for pid in identity.get('children',{})]}
                external=competing_workers(None,monitored)
                review=None
                if self.review_evidence is not None:
                    from app.application.outfit_review.student1_review_execution import ReviewRun
                    review=ReviewRun(binding,self.review_evidence)
                with OwnedJob() as owned, ExitStack() as monitors:
                    guard=monitors.enter_context(Guard.for_student1_review(folder,identity,review,monitor_job=owned,additional_activity=external)
                    if review is not None else Guard(folder,identity,monitor_job=owned,additional_activity=external)
                    if self.experiment is None else Guard.for_student1_desktop(folder,identity,self.experiment,
                        monitor_job=owned,additional_activity=external))
                    stage='initial_safety_admission'
                    admission=guard.preflight()
                    stage='source_verification'
                    if sha256(MODEL.read_bytes()).hexdigest()!=WEIGHTS_SHA or binding['model_sha256']!=WEIGHTS_SHA:
                        raise ValueError('Pinned segmentation weights differ')
                    if sha256(png).hexdigest()!=binding['stored_png_sha256']:
                        raise ValueError('Trusted photo changed before extraction')
                    permit=uuid4().hex
                    request=dict(permit=permit,binding=binding,run_id=uuid4().hex,source_files=source_hashes())
                    (folder/'request.json').write_text(json.dumps(request))
                    (folder/'input.png').write_bytes(png)
                    with guard.lock:
                        if competing_workers(None,monitored,owned_job=owned,expected_external=external)!=external:raise RuntimeError('GPU context inventory changed after admission')
                    progress('extracting')
                    env={**os.environ,'YOLO_AUTOINSTALL':'false',
                        'YOLO_OFFLINE':'true',
                        'ULTRALYTICS_AUTOINSTALL':'false','YOLO_CONFIG_DIR':str(folder/'yolo'),
                        'PYTHONDONTWRITEBYTECODE':'1'}
                    proc=None
                    began=time.monotonic()
                    with (folder/'native.log').open('w') as native:
                        try:
                            with guard.lock:
                                stage='pre_spawn_safety_admission'
                                admission=guard.preflight()  # Fresh check immediately before spawn.
                                if competing_workers(None,monitored,owned_job=owned,expected_external=external)!=external:raise RuntimeError('GPU context inventory changed before spawn')
                                command_tail=['-m','app.development.outfit_review_pilot.student1_worker',str(folder)]
                                proc=subprocess.Popen([sys.executable,*command_tail],
                                    cwd=BACKEND,env=env,stdin=subprocess.PIPE,stdout=native,stderr=subprocess.STDOUT,
                                    # A detached venv redirector can allocate a new
                                    # terminal for its interpreter, outside this job.
                                    # No-window keeps stdio pipes while preventing
                                    # that GPU host; attach before interpreter startup.
                                    creationflags=0x08000004,text=True)
                                worker_spawned=True
                                stage='worker_ownership'
                                guard.attach(proc)
                                owned.attach(proc.pid)  # Failure never sends the loading permit.
                                owned.resume(proc.pid)  # Job inheritance established before venv execution.
                                stage='pre_permit_safety_admission'
                                admission=guard.preflight()  # Child still waits: fresh admission before model imports.
                                proc.stdin.write(permit+'\n');proc.stdin.flush();model_loading_permitted=True
                                stage='permitted_extraction'
                            checked=time.monotonic()
                            while proc.poll() is None:
                                guard.safe()
                                if time.monotonic()-began>180:
                                    raise TimeoutError('Clothes extraction timed out; manual details are preserved')
                                if (folder/'capture.json').is_file():break
                                if time.monotonic()-checked>=1:
                                    with guard.lock:
                                        if competing_workers(proc.pid,monitored,owned_job=owned,expected_external=external)!=external:raise RuntimeError('GPU context inventory changed during extraction')
                                    checked=time.monotonic()
                                if sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())>80*1024**2:
                                    raise ValueError('Private worker output limit exceeded')
                                time.sleep(.2)
                            guard.safe()
                            if proc.poll() is not None:
                                raise RuntimeError('The clothing extractor failed. Your manual details are preserved; technical output is retained privately.')
                            if sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())>80*1024**2:
                                raise ValueError('Private worker output limit exceeded')
                            raw=(folder/'capture.json').read_bytes()
                            if len(raw)>1024**2:
                                raise ValueError('Oversized extraction response')
                            capture=json.loads(raw)
                            provenance=capture['provenance']
                            if (provenance['run_id']!=request['run_id'] or provenance['source_files']!=request['source_files']
                                    or source_hashes()!=request['source_files'] or provenance['weights_sha256']!=binding['model_sha256']
                                    or not isinstance(provenance['device'],str) or not provenance['device']):
                                raise ValueError('Extraction run, source, device or model identity differs')
                            rows=capture['output']['results']
                            if len(rows)>24:
                                raise ValueError('Oversized garment inventory')
                            media=[{kind:(folder/f'{index}-{kind}.png').read_bytes() for kind in ('mask_png','crop_png')}
                                for index in range(len(rows))]
                            projection=reconstruct(capture,png,media,expected_binding=binding,expected_capture_sha256=digest(capture))
                            guard.safe()
                            # The trusted worker waits after publishing, so all
                            # provenance/media validation occurs while its native
                            # ownership proof is still live. Stop/join monitors
                            # before acknowledging the expected process exit.
                            stage='worker_result_acknowledgement'
                            monitors.close()
                            if getattr(guard,'unsafe',None):raise RuntimeError('Safety stop: '+guard.unsafe['reason'])
                            proc.stdin.write(permit+'-result-accepted\n');proc.stdin.flush();proc.stdin.close()
                            try:proc.wait(timeout=10)
                            except subprocess.TimeoutExpired:
                                raise TimeoutError('Clothes extraction worker timed out during acknowledged cleanup') from None
                            if proc.returncode!=0:raise RuntimeError('The extraction worker did not acknowledge clean completion')
                            if review is not None:review.retain_final_stage(folder)
                            return dict(capture=capture,media=media,projection=projection,
                                metrics=dict(device=provenance['device'],device_provenance=provenance.get('device_provenance'),device_policy='student1_as_configured',wall_seconds=time.monotonic()-began,
                                    preflight=admission,result_handoff='validated_before_owned_exit',worker_exit_code=proc.returncode))
                        except Exception as error:
                            error.extraction_diagnostics=dict(stage='owned_student1_extraction',
                                raw_capture=locals().get('capture'),
                                native_tail=(folder/'native.log').read_text(errors='replace')[-1200:])
                            raise
                        finally:
                            if proc is not None:
                                if proc.poll() is None:proc.terminate()
                                try:proc.wait(timeout=10)
                                except subprocess.TimeoutExpired:
                                    proc.kill();proc.wait(timeout=10)
                                if proc.stdin is not None and not proc.stdin.closed:proc.stdin.close()
        except Exception as error:
            # Keep admission context even when refusal occurs before worker/log
            # creation. The old failed attempt remains untouched.
            diagnostics=dict(getattr(error,'extraction_diagnostics',None) or {})
            diagnostics['stage']=stage
            if getattr(error,'preparation_diagnostics',None) is not None:
                diagnostics['preparation']=error.preparation_diagnostics
            diagnostics.update(external_gpu_contexts=locals().get('external'),
                backend_identity=locals().get('identity'),safety_stop=getattr(locals().get('guard'),'unsafe',None),
                worker_spawned=worker_spawned,worker_pid=getattr(locals().get('proc'),'pid',None),
                model_loading_permitted=model_loading_permitted,
                inference_began=False if not model_loading_permitted else None)
            monitored=locals().get('guard')
            if monitored is not None and hasattr(monitored,'diagnostics'):
                diagnostics['guard']=monitored.diagnostics()
            error.extraction_diagnostics=diagnostics
            raise
        finally:
            try:
                if review is not None:review.release()
            finally:
                if locked:_GPU_LOCK.release()
                LOCAL_LOCK.release()
