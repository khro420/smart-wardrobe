"""Readiness is metadata only: no workers, attempts, reservations or writes."""
from contextlib import nullcontext
from hashlib import sha256
import json
from datetime import datetime,timedelta
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
import time

import pytest

from app.application.outfit_review import readiness as ready,guard
from app.development.outfit_review_pilot import student1_runtime as runtime
from tests.test_outfit_review_active_student1 import active,BASE,env,source,no_execution
from tests.test_outfit_review_student1_integration import permission


@pytest.fixture
def rig(monkeypatch):
    # This fixture mocks strict quietness, not the desktop monitor. Do not
    # inherit the developer's separately configured local admission profile.
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ADMISSION','strict_quiet_v1')
    state=dict(ram=9,free=4096,gpu=0,jobs=0,busy=False,worker=False,fail=False,frames=0,closed=0)
    class Probe:
        def __enter__(self):return self
        def __exit__(self,*args):state['closed']+=1
        def inventory(self):return {99}
        def free_vram(self):return state['free']
        def sample(self,expected):
            state['frames']+=1
            if state['fail']:raise RuntimeError('PRIVATE_PATH_MUST_NOT_LEAK')
            return dict(version='gpu-engine-activity-1.1.0',time=time.time(),global_valid=True,global_counter_count=1,
                requested_ids=sorted(expected),observed_gpu_pids=[99],counter_count=1,
                samples=[dict(instance='pid_99_luid_0_engtype_3d',status=0,percent=state['gpu'])])
    def workers():
        if state['worker']:raise runtime.ModelWorkerConflict('Another local model worker is running')
    monkeypatch.setattr(ready,'WindowsProbe',Probe)
    monkeypatch.setattr(ready.time,'sleep',lambda seconds:None)
    monkeypatch.setattr(ready,'coordination',lambda:state['busy'])
    monkeypatch.setattr(runtime,'available',lambda:True)
    monkeypatch.setattr(runtime,'check_model_workers',workers)
    monkeypatch.setattr(guard,'discover_backend',lambda:dict(pid=42,created=1.0,exe='PRIVATE_PATH_MUST_NOT_LEAK',children={}))
    monkeypatch.setattr(guard,'job_counts',lambda:dict(processing_jobs=state['jobs'],visualisations=0,group_visualisations=0))
    monkeypatch.setattr(ready.psutil,'virtual_memory',lambda:SimpleNamespace(available=state['ram']*2**30))
    monkeypatch.setattr(ready.psutil,'Process',lambda pid:SimpleNamespace(create_time=lambda:1.0 if pid==42 else 2.0,name=lambda:'desktop.exe'))
    return state


@pytest.mark.parametrize('changes,expected',[
    ({},'ready'),({'gpu':.2},'gpu_activity'),({'ram':7.99},'insufficient_ram'),({'free':511},'insufficient_vram'),
    ({'jobs':1},'conflicting_processing'),({'busy':True},'conflicting_processing'),({'worker':True},'conflicting_processing'),
    ({'fail':True},'unable_to_verify')])
def test_readiness_outcomes_and_no_private_diagnostics(rig,changes,expected):
    rig.update(changes);value=ready.check()
    assert value['status']==expected and value['ready']==(expected=='ready')
    assert value['attempt_consumed'] is False and value['resources_reserved'] is False and value['extraction_rechecks'] is True
    assert 'PRIVATE_PATH_MUST_NOT_LEAK' not in json.dumps(value)
    if expected=='ready':assert rig['frames']==5 and value['checks']['quiet_gpu']['consecutive']==5
    if expected=='gpu_activity':assert value['diagnostics']['contributors'][0]['name']=='desktop.exe'


def test_readiness_requires_authentication_and_changes_no_saved_photo_or_attempt(active,rig):
    client,store,_,photo,clock,execution=active
    # Existing active fixture's extractor counts calls; readiness must never call it.
    before={str(p):sha256(p.read_bytes()).hexdigest() for p in store.root.rglob('*') if p.is_file()}
    response=client.get(BASE+'/readiness');assert response.status_code==200,response.text
    assert response.json()['ready'] and execution['calls']==0
    after={str(p):sha256(p.read_bytes()).hexdigest() for p in store.root.rglob('*') if p.is_file()}
    assert before==after and not list(store.root.rglob('attempt.json'))
    # It works before any photo and without constructing another store as well.
    del client.headers['Authorization'];assert client.get(BASE+'/readiness').status_code==401


def test_readiness_before_any_upload_never_constructs_a_store(env,rig,monkeypatch):
    from app.api import outfit_review_active_routes as routes
    client,store,app=env;app.include_router(routes.router,prefix='/api/v1')
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED','true')
    def forbidden():raise AssertionError('Readiness must not initialize photo storage')
    monkeypatch.setattr(routes,'instance',forbidden)
    assert client.get(BASE+'/readiness').json()['ready']
    assert not list(store.root.rglob('*'))


def test_resources_changing_before_final_snapshot_are_not_reported_ready(rig,monkeypatch):
    original=ready.WindowsProbe.sample
    def sample(self,expected):
        value=original(self,expected)
        if rig['frames']==5:rig['ram']=7
        return value
    monkeypatch.setattr(ready.WindowsProbe,'sample',sample)
    result=ready.check()
    assert result['status']=='insufficient_ram' and result['checks']['ram']['met'] is False


def test_readiness_never_calls_an_extractor_or_acquires_an_evaluation_lease(rig,monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('Unexpected worker or lease')
    monkeypatch.setattr(runtime,'execution_lease',forbidden)
    monkeypatch.setattr(runtime.Student1Extractor,'__call__',forbidden)
    assert ready.check()['ready']
    assert not ready.LOCAL_LOCK.locked() and not ready._GPU_LOCK.locked()


def test_overlapping_check_does_not_retry_or_reserve_gpu(rig):
    with ready.CHECK_LOCK:
        value=ready.check();assert not value['ready'] and value['diagnostics']['code']=='check_in_progress'
    assert rig['frames']==0


def test_changed_pid_or_invalid_monitor_is_never_ready(rig,monkeypatch):
    monkeypatch.setattr(ready.psutil,'Process',lambda pid:SimpleNamespace(create_time=lambda:55,name=lambda:'unverified.exe'))
    value=ready.check();assert value['status']=='unable_to_verify' and not value['diagnostics']['contributors']


@pytest.mark.parametrize('reason',[
    'Preload available RAM below8GiB; model not started',
    'Preflight stop: GPU activity monitor ended',
    'Preflight stop: Cannot establish backend/job state: Owned process exited during identity verification',
])
def test_ready_snapshot_cannot_bypass_real_extraction_admission(rig,monkeypatch,tmp_path,reason):
    assert ready.check()['ready']
    from app.application.outfit_review import windows_job
    class Refuse:
        def __init__(self,*args,**kwargs):self.lock=RLock()
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def preflight(self):raise RuntimeError(reason)
    monkeypatch.setattr(guard,'Guard',Refuse)
    monkeypatch.setattr(windows_job,'OwnedJob',lambda:nullcontext())
    monkeypatch.setattr(runtime,'execution_lease',lambda:nullcontext())
    monkeypatch.setattr(runtime,'competing_workers',lambda *args:{99:2.0})
    with pytest.raises(RuntimeError) as refused:
        runtime.Student1Extractor()(b'NOT_AN_IMAGE_NEVER_LOADED',{},lambda stage:None)
    assert str(refused.value)==reason
    assert refused.value.extraction_diagnostics['stage']=='initial_safety_admission'
    assert refused.value.extraction_diagnostics['worker_spawned'] is False
    assert refused.value.extraction_diagnostics['model_loading_permitted'] is False
    assert not ready.LOCAL_LOCK.locked() and not ready._GPU_LOCK.locked()


def test_readiness_is_not_an_extraction_approval(active,rig):
    client,_,_,photo,_,execution=active;snapshot=client.get(BASE+'/readiness').json();assert snapshot['ready']
    data=permission();data['readiness_approval']=snapshot
    assert client.post(f'{BASE}/photos/{photo}/extract',json=data).status_code==422
    assert execution['calls']==0


def test_native_pdh_local_filetime_conversion_preserves_real_age():
    from app.application.outfit_review.readiness_windows import pdh_timestamp
    wall=datetime.now().replace(microsecond=0)
    for age in (0,10):
        local=wall-timedelta(seconds=age)
        ticks=int((local-datetime(1601,1,1)).total_seconds()*10_000_000)
        assert abs(pdh_timestamp(ticks)-local.timestamp())<.001
