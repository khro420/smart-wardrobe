"""E18.7 CPU-only tests. Research fixtures are synthetic test doubles, not people."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from threading import Event
import asyncio
import json
import os
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.development import student1_desktop_experiment as e
from app.api import student1_desktop_experiment_routes as routes
from app.application.outfit_review import guard as g
from app.application.outfit_review.runtime import LOCAL_LOCK
from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
REAL_COVERAGE=e.coordinator_coverage
REAL_LISTENER=e.backend_listener
REAL_SNAPSHOT=e.capture_snapshot
REAL_PROCESS=__import__('psutil').Process


CONSENT=dict(execution_permitted=True,games_closed=True,jobs_idle=True,accept_desktop_risk=True)


@pytest.fixture
def rig(tmp_path,monkeypatch):
    monkeypatch.setattr(e,'_ACTIVE',None);monkeypatch.setattr(e,'_IN_FLIGHT',0)
    monkeypatch.setattr(e,'coordinator_coverage',lambda:None)
    monkeypatch.setattr(e,'recovery_sample',lambda:dict(available_ram_gib=9,commit_headroom_gib=12,gpu_free_mib=4096))
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','development');monkeypatch.setenv(e.FLAG,e.VERSION)
    monkeypatch.setattr(e,'backend_listener',lambda:None)
    backend=tmp_path/'backend';(backend/'models/cv').mkdir(parents=True)
    (backend/'models/cv/best.pt').write_bytes(b'CPU_MOCK_NOT_MODEL');(backend/'.env').write_text('CPU_TEST_ONLY=true')
    monkeypatch.setattr(e,'BACKEND',backend)
    refs={'models/cv/best.pt':e.WEIGHTS_SHA,'.env':sha256(b'CPU_TEST_ONLY=true').hexdigest()}
    monkeypatch.setattr(e,'artifacts',lambda:deepcopy(refs))
    payload=BytesIO();Image.new('RGB',(128,192),'purple').save(payload,format='PNG');payload=payload.getvalue()
    from app.application.outfit_review.images import prepare_image
    identity,png=prepare_image(payload)
    source=dict(original_sha256=sha256(payload).hexdigest(),stored_png_sha256=sha256(png).hexdigest(),
        pixels_sha256=identity.oriented_pixels_sha256,width=128,height=192)
    monkeypatch.setattr(e,'SOURCE',source)
    root=tmp_path/'private';root.mkdir();clock=[1000.]
    plan=dict(version=e.VERSION,experiment_id='E187CPUONLY',owner_sha256=sha256(b'UNIT_ACCOUNT').hexdigest(),
        source=source,artifacts=deepcopy(refs),policy=e.POLICY)
    (root/'PLAN.json').write_text(json.dumps(plan))
    store=e.Store(root,clock=lambda:clock[0]);store.restore_source('UNIT_ACCOUNT',payload,True)
    pid=os.getpid()
    snapshot=dict(backend=dict(pid=pid,created=1.,children={},exe='CPU_TEST_BACKEND'),
        identities={str(pid):1.,'99':2.},contexts=[99],instances=['pid_99_luid_0_engtype_3D'],
        prepared_at=1000.,frames=[dict(cpu_fixture=True)])
    monkeypatch.setattr(e,'capture_snapshot',lambda:deepcopy(snapshot))
    monkeypatch.setattr(g,'discover_backend',lambda:deepcopy(snapshot['backend']))
    monkeypatch.setattr(g,'job_counts',lambda:dict(processing_jobs=0,visualisations=0,group_visualisations=0))
    monkeypatch.setattr(e.runtime,'check_model_workers',lambda *a,**kw:None)
    monkeypatch.setattr(e.runtime,'gettempdir',lambda:str(tmp_path))
    class Probe:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def inventory(self):return {99}
        def free_vram(self):return 4096
    monkeypatch.setattr(e,'WindowsProbe',Probe)
    monkeypatch.setattr(e.budgets,'memory_budget',lambda:dict(sampled_at=time.monotonic(),available_ram_gib=9,commit_headroom_gib=12))
    monkeypatch.setattr(g.psutil,'Process',lambda pid:SimpleNamespace(create_time=lambda:1. if pid==os.getpid() else 2.,children=lambda recursive:[]))
    monkeypatch.setattr(g.psutil,'virtual_memory',lambda:SimpleNamespace(available=9*2**30))
    return SimpleNamespace(store=store,plan=plan,clock=clock,snapshot=snapshot,payload=payload,refs=refs,root=root,tmp=tmp_path)


def approve(rig):
    prepared=rig.store.prepare('UNIT_ACCOUNT')
    return rig.store.authorize('UNIT_ACCOUNT',prepared['plan_sha256'],prepared['snapshot_sha256'],deepcopy(CONSENT))


def take(rig):
    auth=approve(rig)
    return rig.store.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token']),auth


def frame(rig,stamp=None,percent=.27,engine='3D',pid=99):
    return dict(version='gpu-engine-activity-1.1.0',time=time.time() if stamp is None else stamp,global_valid=True,
        global_counter_count=1,requested_ids=[os.getpid(),99],observed_gpu_pids=[pid],counter_count=1,
        samples=[dict(instance=f'pid_{pid}_luid_0_engtype_{engine}',status=0,percent=percent)])


def factory(rig,session):
    return g.Guard.for_student1_desktop(rig.tmp/'worker',rig.snapshot['backend'],session,
        monitor_job=SimpleNamespace(owns=lambda *a:False),additional_activity={99:2.})


def test_production_and_qwen_have_no_activity_exception(rig):
    prod=g.Guard(rig.tmp,rig.snapshot['backend'],additional_activity={99:2.})
    for _ in range(2):prod.observe_activity(frame(rig))
    assert prod.unsafe and prod.policy.quiet==0 and prod.desktop_experiment is None
    with pytest.raises(PermissionError):factory(rig,object())
    with pytest.raises(TypeError):g.Guard(rig.tmp,{},desktop_experiment=object())


def test_sealed_session_requires_actual_backend_locks_and_lease(rig):
    session,_=take(rig)
    with pytest.raises(PermissionError):factory(rig,session)
    with LOCAL_LOCK,_GPU_LOCK:
        with pytest.raises(FileNotFoundError):factory(rig,session)
        with e.runtime.execution_lease():
            guard=factory(rig,session)
            assert guard.desktop_experiment is session
    assert not LOCAL_LOCK.locked() and not _GPU_LOCK.locked()


def test_five_valid_nonquiet_frames_keep_original_counterfactual(rig):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);start=time.time()-4
        for i in range(5):guard.observe_activity(frame(rig,start+i),start+i)
        guard.gpu_last=guard.jobs_last=time.monotonic();guard.free_gpu=4096
        result=guard.preflight()
        assert result['consecutive_valid_activity_samples']==5
        assert result['consecutive_quiet_activity_samples']==0
        assert guard.unsafe is None and guard.policy.active==5
        assert guard.activity_history[-1]['original_policy_would_admit'] is False
        assert guard.activity_history[-1]['original_policy_reason']
    if session.probe:session.probe.__exit__(None,None,None)


@pytest.mark.parametrize('change',[
    dict(engine='Compute_0'),dict(engine='CUDA'),dict(engine='unknown'),dict(pid=88),
])
def test_foreign_compute_unknown_engine_or_gpu_process_refuses(rig,change):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);guard.observe_activity(frame(rig,**change))
        assert guard.unsafe and session.valid_intervals==0


def test_changed_engine_instance_and_invalid_telemetry_refuse(rig):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);value=frame(rig);value['samples'][0]['instance']='pid_99_luid_new_engtype_3D'
        guard.observe_activity(value);assert guard.unsafe
    assert e.graphics_frame(frame(rig),True,{99,os.getpid()})
    with pytest.raises(RuntimeError):e.graphics_frame(frame(rig),False,{99,os.getpid()})


def test_native_and_powershell_instance_spelling_match_without_changing_raw_evidence(rig):
    approved='pid_99_luid_0x00000000_0x0000EC0F_phys_0_eng_0_engtype_3D'
    value=frame(rig);value['samples'][0]['instance']=approved.lower();before=deepcopy(value)
    assert e.graphics_frame(value,True,{99,os.getpid()},{approved})=={approved.lower()}
    assert value==before
    assert e.graphics_frame(frame(rig),True,{99,os.getpid()},{'pid_99_luid_0_engtype_3d'})


@pytest.mark.parametrize('replacement',[
    'pid_99_luid_0x00000000_0x0000ec0e_phys_0_eng_0_engtype_3d',
    'pid_99_luid_0x00000000_0x0000ec0f_phys_1_eng_0_engtype_3d',
    'pid_99_luid_0x00000000_0x0000ec0f_phys_0_eng_1_engtype_3d',
    'pid_98_luid_0x00000000_0x0000ec0f_phys_0_eng_0_engtype_3d',
    'pid_099_luid_0x00000000_0x0000ec0f_phys_0_eng_0_engtype_3d',
    'pid_99_luid_0x00000000_0x0000ec0f_phys_0_eng_0_engtype_copy',
    'pid_99_luid_0x00000000_0x0000ec0f_phys_0_eng_0_engtype_3d ',
])
def test_case_comparison_cannot_hide_numeric_context_or_engine_changes(rig,replacement):
    approved='pid_99_luid_0x00000000_0x0000EC0F_phys_0_eng_0_engtype_3D'
    value=frame(rig);value['samples'][0]['instance']=replacement
    with pytest.raises(RuntimeError):e.graphics_frame(value,True,{99,os.getpid()},{approved})


def test_case_equivalence_preserves_zero_unknown_and_explicit_compute_rules(rig):
    approved='pid_99_luid_0_engtype_LegacyOverlay';value=frame(rig,engine='legacyoverlay',percent=0)
    assert e.graphics_frame(value,True,{99,os.getpid()},{approved})
    value['samples'][0]['percent']=1e-12
    with pytest.raises(RuntimeError,match='Active unclassified'):e.graphics_frame(value,True,{99,os.getpid()},{approved})
    compute=frame(rig,engine='compute_0',percent=1e-12)
    with pytest.raises(RuntimeError,match='Explicit foreign'):e.graphics_frame(compute,True,{99,os.getpid()},{'pid_99_luid_0_engtype_Compute_0'})


def test_case_equivalence_reaches_five_valid_intervals_and_still_records_counterfactual(rig):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);start=time.time()-4
        for i in range(5):guard.observe_activity(frame(rig,stamp=start+i,engine='3d'),start+i)
        guard.gpu_last=guard.jobs_last=time.monotonic();guard.free_gpu=4096
        assert guard.preflight()['consecutive_valid_activity_samples']==5
        assert guard.policy.quiet==0 and guard.unsafe is None
        assert all(row['original_policy_would_admit'] is False for row in guard.activity_history)
        assert session.auth['snapshot']['instances']==['pid_99_luid_0_engtype_3D']
    if session.probe:session.probe.__exit__(None,None,None)


def test_specific_experimental_refusal_is_not_relabelled_as_generic_sustained_activity(rig):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);stamp=time.time()-1
        guard.observe_activity(frame(rig,stamp=stamp),stamp)
        guard.observe_activity(frame(rig,stamp=stamp+1),stamp+1)
        guard.observe_activity(frame(rig,stamp=stamp+2,engine='Unclassified',percent=.27),stamp+2)
        assert guard.unsafe['reason']=='Active unclassified GPU engine; research activity cannot be verified'
        assert session.activity_failure['message']==guard.unsafe['reason']


@pytest.mark.parametrize('boundary',['initial','pre_spawn','pre_permit','runtime'])
@pytest.mark.parametrize('tamper',['none','birth','context','vram','telemetry','engine'])
def test_real_guard_checks_all_loading_boundaries_with_cpu_only_metadata(rig,monkeypatch,boundary,tamper):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);start=time.time()-4
        for i in range(5):guard.observe_activity(frame(rig,stamp=start+i,engine='3d'),start+i)
        guard.gpu_last=guard.jobs_last=time.monotonic();guard.free_gpu=4096
        for stage in ('initial','pre_spawn','pre_permit','runtime'):
            if stage==boundary and tamper!='none':
                session.last_check=0
                if tamper=='birth':monkeypatch.setattr(e.psutil,'Process',lambda pid:SimpleNamespace(create_time=lambda:999.))
                if tamper=='context':monkeypatch.setattr(e.WindowsProbe,'inventory',lambda _: {99,88})
                if tamper=='vram':guard.free_gpu=511
                if tamper=='telemetry':guard.activity_last=time.monotonic()-g.STALE-1
                if tamper=='engine':guard.observe_activity(frame(rig,stamp=start+5,engine='NewContext',percent=0),start+5)
                with pytest.raises(RuntimeError):guard.safe() if stage=='runtime' else guard.preflight()
                break
            result=guard.safe() if stage=='runtime' else guard.preflight()
            if stage!='runtime':assert result['consecutive_valid_activity_samples']==5
    if session.probe:session.probe.__exit__(None,None,None)


def test_first_activity_failure_keeps_original_inner_traceback(rig):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session)
        guard.observe_activity(frame(rig,engine='new_engine',percent=0))
        assert guard.unsafe and session.activity_failure['type']=='RuntimeError'
        assert 'graphics_frame' in session.activity_failure['traceback']
        assert len(session.activity_failure['traceback'])<=16384


def test_future_failure_keeps_outer_and_original_monitor_tracebacks_in_private_record(rig,monkeypatch):
    session,_=take(rig)
    class CPURefusal:
        def __init__(self,*,experiment):assert experiment is session
        def __call__(self,*args):
            with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
                guard=factory(rig,session);guard.observe_activity(frame(rig,engine='new_engine',percent=0))
                raise RuntimeError('Preflight stop: '+guard.unsafe['reason'])
    monkeypatch.setattr(e.runtime,'Student1Extractor',CPURefusal)
    rig.store.execute(session)
    saved=json.loads((rig.root/'FAILURE.json').read_text())
    assert 'Preflight stop:' in saved['message'] and '__call__' in saved['traceback']
    assert 'graphics_frame' in saved['activity_failure']['traceback']
    assert len(saved['traceback'])<=16384 and len(saved['activity_failure']['traceback'])<=16384
    assert rig.store.status('UNIT_ACCOUNT',rig.plan['experiment_id'])['state']=='failed'
    assert not LOCAL_LOCK.locked() and not _GPU_LOCK.locked() and e._ACTIVE is None


@pytest.mark.skipif(not os.getenv('SMART_WARDROBE_RETAINED_DESKTOP_EVIDENCE'),reason='Private retained evidence supplied explicitly only')
def test_retained_native_approval_and_runtime_counter_spelling_agree_without_rewriting_files():
    root=Path(os.environ['SMART_WARDROBE_RETAINED_DESKTOP_EVIDENCE'])
    paths=[root/'AUTHORIZATION.json',root/'evidence/ACTIVITY.jsonl',root/'evidence/DESKTOP_RESOURCES.jsonl']
    before={p:sha256(p.read_bytes()).hexdigest() for p in paths}
    snapshot=json.loads(paths[0].read_text())['snapshot'];frames=[json.loads(line) for line in paths[1].read_text().splitlines()]
    owned={row['pid'] for line in paths[2].read_text().splitlines() for row in json.loads(line)['workers']}
    expected={int(pid) for pid in snapshot['identities']}
    assert frames
    for value in frames:
        valid,_=g.measured_activity(value,set(value['requested_ids']),value['time'])
        assert valid and set(value['observed_gpu_pids'])-expected<=owned
        filtered=dict(value,observed_gpu_pids=[pid for pid in value['observed_gpu_pids'] if pid in expected])
        assert e.graphics_frame(filtered,valid,expected,set(snapshot['instances']))
        assert {row['instance'].lower() for row in value['samples']}<={name.lower() for name in snapshot['instances']}
    assert all(sha256(p.read_bytes()).hexdigest()==checksum for p,checksum in before.items())


@pytest.mark.parametrize('kind',['wrong_token','expired','wrong_experiment','configuration','source','model'])
def test_refused_invocation_consumes_authorization(rig,kind):
    auth=approve(rig);experiment=auth['experiment_id'];token=auth['token']
    if kind=='wrong_token':token='0'*64
    if kind=='expired':rig.clock[0]+=301
    if kind=='wrong_experiment':experiment='OTHER'
    if kind=='configuration':rig.refs['.env']='0'*64
    if kind=='source':(rig.root/'source.png').write_bytes(b'changed')
    if kind=='model':rig.refs['models/cv/best.pt']='0'*64
    with pytest.raises((PermissionError,ValueError)):rig.store.take('UNIT_ACCOUNT',experiment,token)
    assert (rig.root/'USE.json').exists()
    with pytest.raises(FileExistsError):rig.store.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])


def test_missing_auth_burns_attempt_and_other_owner_cannot_burn_it(rig):
    with pytest.raises(PermissionError):rig.store.take('OTHER_ACCOUNT',rig.plan['experiment_id'],'0'*64)
    assert not (rig.root/'USE.json').exists()
    with pytest.raises(FileNotFoundError):rig.store.take('UNIT_ACCOUNT',rig.plan['experiment_id'],'0'*64)
    assert (rig.root/'USE.json').exists()


def test_standalone_process_cannot_claim_backend_coordination(rig,monkeypatch):
    monkeypatch.setattr(e.psutil,'net_connections',lambda **kw:[SimpleNamespace(pid=os.getpid()+1,status='LISTEN',laddr=SimpleNamespace(port=8000))])
    with pytest.raises(PermissionError,match='backend8000'):REAL_LISTENER()


def test_multiple_backend_workers_cannot_claim_process_local_exclusivity(rig,monkeypatch):
    monkeypatch.setattr(e.psutil,'net_connections',lambda **kw:[SimpleNamespace(pid=pid,status='LISTEN',laddr=SimpleNamespace(port=8000)) for pid in (os.getpid(),os.getpid()+1)])
    with pytest.raises(PermissionError,match='one verified'):REAL_LISTENER()


def test_runtime_completed_worker_is_not_checked_as_a_live_root(rig,monkeypatch):
    session,_=take(rig);calls=[]
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);guard.proc=SimpleNamespace(pid=123456,poll=lambda:0)
        monkeypatch.setattr(e.runtime,'check_model_workers',lambda pid,**kw:calls.append(pid))
        session.check(guard)
    assert calls==[None]
    if session.probe:session.probe.__exit__(None,None,None)


def test_resource_and_detailed_engine_evidence_is_private_and_does_not_count_admission(rig,monkeypatch):
    session,_=take(rig)
    monkeypatch.setattr(e.budgets,'memory_budget',lambda:dict(sampled_at=time.monotonic(),available_ram_gib=9,commit_headroom_gib=12))
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);guard.folder.mkdir();guard.free_gpu=4096
        session.check(guard)
        session.probe_started-=2
        session.probe.sample=lambda targets:frame(rig)
        session.sample(guard)
        assert session.valid_intervals==0
        resource=json.loads((guard.folder/'DESKTOP_RESOURCES.jsonl').read_text())
        assert resource['commit_headroom_gib']==12 and resource['gpu_free_mib']==4096
        assert json.loads((guard.folder/'OWNED_ENGINES.jsonl').read_text())['samples'][0]['percent']==.27
    session.probe.__exit__(None,None,None)


def test_missing_recovery_telemetry_cannot_claim_verified_baseline(rig,monkeypatch):
    session,_=take(rig)
    monkeypatch.setattr(e,'recovery_sample',lambda:(_ for _ in ()).throw(RuntimeError('unavailable recovery')))
    assert session.cleanup_state()['verified'] is False


def test_prepare_is_not_permission_and_wrong_or_stale_approvals_refuse(rig):
    prepared=rig.store.prepare('UNIT_ACCOUNT')
    assert not prepared['authorized'] and not (rig.root/'USE.json').exists()
    with pytest.raises(PermissionError):rig.store.authorize('UNIT_ACCOUNT',prepared['plan_sha256'],prepared['snapshot_sha256'],{})
    with pytest.raises(ValueError):rig.store.authorize('UNIT_ACCOUNT','0'*64,prepared['snapshot_sha256'],CONSENT)
    rig.clock[0]+=31
    with pytest.raises(ValueError):rig.store.authorize('UNIT_ACCOUNT',prepared['plan_sha256'],prepared['snapshot_sha256'],CONSENT)


def preparation_probe(rig,monkeypatch,engine='3D',percent=0):
    """Real preparation control flow, synthetic counters only; no GPU queries."""
    state=dict(samples=0,closed=False)
    class Probe:
        def __enter__(self):return self
        def __exit__(self,*args):state['closed']=True
        def inventory(self):return {99}
        def free_vram(self):return 4096
        def sample(self,expected):
            state['samples']+=1
            value=frame(rig,engine=engine,percent=percent)
            value['requested_ids']=sorted(expected)
            value['samples']=value['samples'] if 99 in expected else []
            value['counter_count']=len(value['samples'])
            return value
    monkeypatch.setattr(e,'capture_snapshot',REAL_SNAPSHOT)
    monkeypatch.setattr(e,'WindowsProbe',Probe)
    ticks=[time.time()]
    monkeypatch.setattr(e.time,'sleep',lambda seconds:ticks.__setitem__(0,ticks[0]+seconds))
    monkeypatch.setattr(e.time,'time',lambda:ticks[0])
    return state


@pytest.mark.parametrize('engine',['LegacyOverlay','OFA_0','Security','VR','Unrecognized',''])
def test_active_unclassified_engine_refuses_and_records_exact_stage(rig,monkeypatch,engine):
    state=preparation_probe(rig,monkeypatch,engine,percent=.000001)
    original={p.name:p.read_bytes() for p in rig.root.iterdir()}
    monkeypatch.setattr(e.runtime,'Student1Extractor',lambda **kw:pytest.fail('No extractor during preparation'))
    with pytest.raises(RuntimeError,match='Active unclassified GPU engine'):
        rig.store.prepare('UNIT_ACCOUNT')
    records=list(rig.root.glob('PREPARATION_FAILURE_*.json'));assert len(records)==1
    saved=json.loads(records[0].read_text())
    assert saved['exception_type']=='RuntimeError' and 'graphics_frame' in saved['traceback']
    assert saved['diagnostics']['stage']=='gpu_engine_policy' and saved['diagnostics']['interval']==1
    assert saved['diagnostics']['frames'][0]['samples'][0]['instance'].endswith('_engtype_'+engine)
    assert saved['diagnostics']['frames'][0]['samples'][0]['percent']==.000001
    assert saved['failing_function']=='graphics_frame' and len(saved['traceback'])<=16384
    assert saved['diagnostics']['resources'][0]['available_ram_gib']==9
    assert saved['diagnostics']['backend']==rig.snapshot['backend']
    assert state==dict(samples=2,closed=True)
    assert rig.store.snapshot is None and rig.store.active is None and e._ACTIVE is None
    assert all((rig.root/name).read_bytes()==payload for name,payload in original.items())
    assert {p.name for p in rig.root.iterdir()}==set(original)|{records[0].name}


@pytest.mark.parametrize('engine',['LegacyOverlay','OFA_0','Security','VR','DriverSpecificName',''])
def test_valid_zero_unclassified_engine_remains_recorded_without_classification(rig,monkeypatch,engine):
    state=preparation_probe(rig,monkeypatch,engine)
    result=rig.store.prepare('UNIT_ACCOUNT')
    assert state==dict(samples=6,closed=True) and result['authorized'] is False
    assert len(result['activity']['frames'])==5 and len(result['activity']['resources'])==6
    assert result['activity']['instances']==[f'pid_99_luid_0_engtype_{engine}']
    assert result['activity']['loading_admission_performed'] is False
    assert {p.name for p in rig.root.iterdir()}=={'PLAN.json','source.png'}


@pytest.mark.parametrize('percent',[float('nan'),float('inf'),-.001,True,'0'])
def test_unknown_zero_rule_cannot_accept_invalid_counter_values(rig,percent):
    value=frame(rig,percent=percent,engine='DriverSpecificName')
    with pytest.raises(RuntimeError,match='unreliable'):e.graphics_frame(value,True,{99,os.getpid()})


def test_unknown_engine_activation_after_approval_immediately_stops_experiment(rig):
    session,_=take(rig)
    session.auth['snapshot']['instances'].append('pid_99_luid_0_engtype_LegacyOverlay')
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session)
        guard.observe_activity(frame(rig,percent=0,engine='LegacyOverlay'))
        assert session.valid_intervals==1 and guard.unsafe is None
        guard.observe_activity(frame(rig,stamp=time.time()+1,percent=.000001,engine='LegacyOverlay'),time.time()+1)
        assert guard.unsafe and 'Active unclassified' in guard.unsafe['reason']
        assert session.valid_intervals==0


@pytest.mark.parametrize('previous_version',['student1-desktop-one-use-e18-7-v1','student1-desktop-one-use-e18-7-recovery-v1'])
def test_original_flag_and_frozen_plan_cannot_select_recovery_profile(rig,monkeypatch,previous_version):
    with monkeypatch.context() as old:
        old.setenv(e.FLAG,previous_version)
        with pytest.raises(PermissionError):rig.store.prepare('UNIT_ACCOUNT')
    plan=deepcopy(rig.plan);plan['version']=previous_version
    (rig.root/'PLAN.json').write_text(json.dumps(plan))
    with pytest.raises(ValueError):rig.store.prepare('UNIT_ACCOUNT')
    assert not (rig.root/'USE.json').exists()


def test_recovery_routes_use_separate_store_without_migrating_old_records(rig,monkeypatch):
    monkeypatch.setenv('LOCALAPPDATA',str(rig.tmp))
    routes.instance.cache_clear()
    try:
        assert routes.instance().root==rig.tmp/'SmartWardrobe'/e.STORE_DIRECTORY
        assert not routes.instance().root.exists()
        assert e.STORE_DIRECTORY!='student1-desktop-experiment-e18-7'
    finally:routes.instance.cache_clear()


def test_preparation_does_not_misrepresent_low_ram_as_model_admission(rig,monkeypatch):
    preparation_probe(rig,monkeypatch,'LegacyOverlay')
    monkeypatch.setattr(e.budgets,'memory_budget',lambda:dict(sampled_at=time.monotonic(),available_ram_gib=6.5,commit_headroom_gib=12))
    result=rig.store.prepare('UNIT_ACCOUNT')
    assert all(row['preload_ram_sufficient'] is False for row in result['activity']['resources'])
    assert result['authorized'] is False and result['activity']['loading_admission_performed'] is False
    assert e.POLICY['preload_ram_gib']==8 and g.budgets.PRODUCTION.ram_gib==8


@pytest.mark.parametrize('kind',['repeated','stale','invalid_zero'])
def test_zero_engine_rule_preserves_sampling_completeness_and_continuity(rig,monkeypatch,kind):
    preparation_probe(rig,monkeypatch,'LegacyOverlay')
    original=e.WindowsProbe.sample;last=[None]
    def sample(self,expected):
        value=original(self,expected)
        if expected:
            if kind=='invalid_zero':value['global_valid']=False
            if kind=='stale':value['time']-=4
            if kind=='repeated':
                if last[0] is not None:value['time']=last[0]
                last[0]=value['time']
        return value
    monkeypatch.setattr(e.WindowsProbe,'sample',sample)
    with pytest.raises(RuntimeError):rig.store.prepare('UNIT_ACCOUNT')
    saved=json.loads(next(rig.root.glob('PREPARATION_FAILURE_*.json')).read_text())
    assert saved['diagnostics']['stage'] in ('gpu_activity_validation','gpu_engine_policy')
    assert rig.store.snapshot is None and not (rig.root/'USE.json').exists()


def test_preparation_traceback_is_bounded_and_resource_failure_is_private(rig,monkeypatch):
    def fail():raise RuntimeError('LONG_CPU_EXCEPTION_'+'x'*20000)
    monkeypatch.setattr(e,'capture_snapshot',fail)
    monkeypatch.setattr(e.budgets,'memory_budget',lambda:(_ for _ in ()).throw(OSError('PRIVATE_RESOURCE_PATH')))
    with pytest.raises(RuntimeError):rig.store.prepare('UNIT_ACCOUNT')
    saved=json.loads(next(rig.root.glob('PREPARATION_FAILURE_*.json')).read_text())
    assert len(saved['traceback'])<=16384 and saved['failing_function']=='fail'
    assert saved['diagnostics']['resource_error']['type']=='OSError'


def test_known_engine_preparation_has_five_valid_frames_without_authorization(rig,monkeypatch):
    state=preparation_probe(rig,monkeypatch)
    result=rig.store.prepare('UNIT_ACCOUNT')
    assert len(result['activity']['frames'])==5 and result['authorized'] is False
    assert state==dict(samples=6,closed=True)
    assert {p.name for p in rig.root.iterdir()}=={'PLAN.json','source.png'}
    assert not LOCAL_LOCK.locked() and not _GPU_LOCK.locked() and e._ACTIVE is None


def test_failed_preparation_invalidates_old_snapshot_without_consuming_authorization(rig,monkeypatch):
    good=rig.store.prepare('UNIT_ACCOUNT');calls=[]
    def fail():
        calls.append(True);raise RuntimeError('PRIVATE_MONITOR_FAILURE')
    monkeypatch.setattr(e,'capture_snapshot',fail)
    with pytest.raises(RuntimeError,match='PRIVATE_MONITOR_FAILURE'):rig.store.prepare('UNIT_ACCOUNT')
    assert calls==[True] and rig.store.snapshot is None
    with pytest.raises(ValueError,match='preparation binding'):
        rig.store.authorize('UNIT_ACCOUNT',good['plan_sha256'],good['snapshot_sha256'],CONSENT)
    assert not any((rig.root/name).exists() for name in ('AUTHORIZATION.json','USE.json','EXECUTION.json'))
    monkeypatch.setattr(e,'capture_snapshot',lambda:deepcopy(rig.snapshot))
    result=rig.store.prepare('UNIT_ACCOUNT')  # Explicit metadata retry only.
    assert result['authorized'] is False and rig.store.snapshot==rig.snapshot
    assert len(list(rig.root.glob('PREPARATION_FAILURE_*.json')))==1


def test_private_preparation_evidence_write_failure_preserves_original_refusal(rig,monkeypatch):
    def fail():raise RuntimeError('ORIGINAL_MONITOR_REFUSAL')
    monkeypatch.setattr(e,'capture_snapshot',fail)
    monkeypatch.setattr(rig.store,'save',lambda *a:(_ for _ in ()).throw(OSError('private disk unavailable')))
    with pytest.raises(RuntimeError,match='ORIGINAL_MONITOR_REFUSAL'):rig.store.prepare('UNIT_ACCOUNT')
    assert rig.store.snapshot is None and rig.store.active is None


def test_http_prepare_keeps_private_exception_and_engine_evidence_off_response(rig,monkeypatch):
    preparation_probe(rig,monkeypatch,'LegacyOverlay',percent=.000001)
    monkeypatch.setattr(routes,'instance',lambda:rig.store)
    app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
    app.dependency_overrides[routes.owner]=lambda:'UNIT_ACCOUNT'
    client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',55000))
    response=client.post('/api/v1/development/student1-desktop/prepare')
    assert response.status_code==503
    assert response.json()=={'detail':'Private research preparation or monitoring failed; no automatic retry'}
    assert len(list(rig.root.glob('PREPARATION_FAILURE_*.json')))==1
    assert 'LegacyOverlay' not in response.text and 'pid_' not in response.text
    assert not (rig.root/'AUTHORIZATION.json').exists() and not (rig.root/'USE.json').exists()


def test_prepare_identity_refusal_preserves_frozen_plan_and_does_not_probe(rig,monkeypatch):
    before=(rig.root/'PLAN.json').read_bytes();rig.refs['.env']='0'*64
    monkeypatch.setattr(e,'capture_snapshot',lambda:pytest.fail('Cannot sample a changed frozen identity'))
    with pytest.raises(ValueError,match='source/model/configuration'):rig.store.prepare('UNIT_ACCOUNT')
    saved=json.loads(next(rig.root.glob('PREPARATION_FAILURE_*.json')).read_text())
    assert saved['diagnostics']['stage']=='frozen_plan_identity'
    assert (rig.root/'PLAN.json').read_bytes()==before and rig.store.snapshot is None


@pytest.mark.parametrize('failing_stage',['monitor_initialization','gpu_process_identity','student1_job_scan'])
def test_preparation_reports_monitor_identity_and_job_exceptions(rig,monkeypatch,failing_stage):
    preparation_probe(rig,monkeypatch)
    if failing_stage=='monitor_initialization':
        class BrokenProbe:
            def __enter__(self):raise RuntimeError('CPU_MOCK_PROBE_UNAVAILABLE')
            def __exit__(self,*args):pass
        monkeypatch.setattr(e,'WindowsProbe',BrokenProbe)
    elif failing_stage=='gpu_process_identity':
        monkeypatch.setattr(e.psutil,'Process',lambda pid:(_ for _ in ()).throw(e.psutil.NoSuchProcess(pid)))
    else:
        monkeypatch.setattr(g,'job_counts',lambda:(_ for _ in ()).throw(RuntimeError('CPU_MOCK_JOB_DB_UNAVAILABLE')))
    with pytest.raises(Exception):rig.store.prepare('UNIT_ACCOUNT')
    saved=json.loads(next(rig.root.glob('PREPARATION_FAILURE_*.json')).read_text())
    assert saved['diagnostics']['stage']==failing_stage and saved['model_execution'] is False
    assert rig.store.snapshot is None and not (rig.root/'USE.json').exists()


def test_duplicate_authorization_and_reuse_cannot_execute_twice(rig):
    auth=approve(rig)
    with pytest.raises(FileExistsError):rig.store.authorize('UNIT_ACCOUNT',e.digest(rig.plan),e.digest(rig.snapshot),CONSENT)
    rig.store.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])
    with pytest.raises(FileExistsError):rig.store.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])
    restarted=e.Store(rig.root,clock=lambda:rig.clock[0])
    with pytest.raises(FileExistsError):restarted.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])


@pytest.mark.parametrize('kind',['jobs','foreign_worker','context','identity','ram','vram','cancel','artifact'])
def test_runtime_guards_are_not_relaxed(rig,monkeypatch,kind):
    session,_=take(rig)
    with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
        guard=factory(rig,session);guard.free_gpu=4096;guard.gpu_last=guard.jobs_last=guard.activity_last=time.monotonic()
        if kind=='jobs':monkeypatch.setattr(g,'job_counts',lambda:{'processing_jobs':1})
        if kind=='foreign_worker':monkeypatch.setattr(e.runtime,'check_model_workers',lambda *a,**kw:(_ for _ in ()).throw(e.runtime.ModelWorkerConflict('foreign model')))
        if kind=='context':monkeypatch.setattr(e.WindowsProbe,'inventory',lambda _: {99,88})
        if kind=='identity':monkeypatch.setattr(e.psutil,'Process',lambda pid:SimpleNamespace(create_time=lambda:999.))
        if kind=='ram':monkeypatch.setattr(g.psutil,'virtual_memory',lambda:SimpleNamespace(available=1*2**30))
        if kind=='vram':guard.free_gpu=511
        if kind=='cancel':session.cancelled.set()
        if kind=='artifact':(e.BACKEND/'.env').write_text('modified config')
        with pytest.raises((RuntimeError,e.runtime.ModelWorkerConflict)):guard.safe()
    if session.probe:session.probe.__exit__(None,None,None)


@pytest.mark.parametrize('failure',[None,RuntimeError('resource veto'),TimeoutError('worker timeout')])
def test_async_job_real_coordination_cleanup_and_no_retry(rig,monkeypatch,failure):
    entered=Event();finish=Event();calls=[]
    class CPUFakeExtractor:
        def __init__(self,*,experiment):self.session=experiment
        def __call__(self,png,binding,progress):
            with LOCAL_LOCK,_GPU_LOCK,e.runtime.execution_lease():
                calls.append(binding);entered.set();assert finish.wait(3)
                if failure:raise failure
                return dict(capture={'cpu_fixture_only':True},metrics={'no_model':True})
    monkeypatch.setattr(e.runtime,'Student1Extractor',CPUFakeExtractor)
    auth=approve(rig);rig.store.start('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])
    assert entered.wait(3)
    assert not _GPU_LOCK.acquire(blocking=False)  # VTON uses THIS same object.
    assert not LOCAL_LOCK.acquire(blocking=False)
    with pytest.raises(ValueError,match='Duplicate execution'):rig.store.execute(rig.store.active)
    assert e._ACTIVE is rig.store.active  # Refused duplicate cannot release the live task's reservation.
    with pytest.raises(FileExistsError):rig.store.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])
    finish.set();deadline=time.monotonic()+3
    while not (rig.root/'OUTCOME.json').exists() and time.monotonic()<deadline:time.sleep(.01)
    outcome=rig.store.status('UNIT_ACCOUNT',auth['experiment_id'])
    assert outcome['state']==('completed' if failure is None else 'failed')
    assert outcome['cleanup']['verified'] and len(calls)==1 and not (rig.tmp/'SmartWardrobe/qwen35-evaluation.lock').exists()


def test_cancel_requires_token_and_does_not_require_unexpired_start_permission(rig):
    session,auth=take(rig);calls=[]
    session.guard=SimpleNamespace(abort=lambda reason:calls.append(reason))
    with pytest.raises(PermissionError):rig.store.cancel('UNIT_ACCOUNT',auth['experiment_id'],'0'*64)
    rig.clock[0]+=301
    assert rig.store.cancel('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])['state']=='cancelling'
    assert session.cancelled.is_set() and calls==['Private research cancelled by owner']


def test_source_cannot_be_replaced_or_restore_an_arbitrary_image(rig):
    with pytest.raises(ValueError):rig.store.restore_source('UNIT_ACCOUNT',b'not this photo',True)
    approve(rig)
    with pytest.raises(ValueError):rig.store.restore_source('UNIT_ACCOUNT',rig.payload,True)


def test_http_disabled_production_authenticated_and_local_only(rig,monkeypatch):
    from app.infrastructure import security
    monkeypatch.setattr(security.revocations,'is_revoked',lambda *a:False)
    monkeypatch.setattr(routes,'instance',lambda:rig.store)
    app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
    client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',55000));base='/api/v1/development/student1-desktop'
    assert client.get(base+'/plan').status_code==401
    client.headers['Authorization']='Bearer '+security.issue_access_token('UNIT_ACCOUNT')
    assert client.get(base+'/plan').status_code==200
    for change in ({'SMART_WARDROBE_ENVIRONMENT':'production'},{e.FLAG:''}):
        with monkeypatch.context() as patch:
            for key,value in change.items():patch.setenv(key,value)
            assert client.get(base+'/plan').status_code==404
    assert client.get(base+'/plan',headers={'Origin':'https://example.com'}).status_code==403
    assert client.post(base+'/start',json={'experiment_id':'E187CPUONLY','token':'0'*64,'model_path':'arbitrary'}).status_code==422
    assert not (rig.root/'USE.json').exists()


def test_inflight_model_setup_refuses_and_consumes_research_authorization(rig):
    auth=approve(rig)
    async def downstream(_):
        assert e._IN_FLIGHT==1
        with pytest.raises(RuntimeError,match='Concurrent model setup'):
            rig.store.take('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])
        return 'CPU response'
    request=SimpleNamespace(method='POST',url=SimpleNamespace(path='/api/v1/processing/jobs'))
    assert asyncio.run(e.request_barrier(request,downstream))=='CPU response'
    assert e._IN_FLIGHT==0 and e._ACTIVE is None and (rig.root/'USE.json').exists()


@pytest.mark.parametrize('path,method,blocked',[
    ('/api/v1/processing/jobs','POST',True),('/api/v1/visualisations/group/detect','POST',True),
    ('/api/v1/visualisations','POST',True),('/api/v1/processing/jobs/id','GET',False),
    ('/api/v1/processing/jobs/id/cancel','POST',False),('/api/v1/development/student1-desktop/cancel','POST',False),
    ('/api/v1/outfit-reviews/id/analyze','POST',True),('/api/v1/outfit-reviews/id/review','POST',True),
])
def test_research_barrier_protects_setup_and_keeps_status_cancel_available(rig,path,method,blocked):
    session,_=take(rig);called=[]
    async def downstream(_):called.append(True);return 'allowed'
    response=asyncio.run(e.request_barrier(SimpleNamespace(method=method,url=SimpleNamespace(path=path)),downstream))
    assert bool(called) is not blocked
    if blocked:assert response.status_code==409
    rig.store.release(session)


def test_unverified_vton_runtime_coordinator_fails_closed(rig,monkeypatch):
    from app.application.ports import visualisation_repository as v
    from app.infrastructure.ai.gpu_runtime import gpu_inference_slot
    monkeypatch.setattr(v,'runtime',lambda:SimpleNamespace(gpu_slot=lambda:None))
    with pytest.raises(RuntimeError,match='coordinator'):REAL_COVERAGE()
    monkeypatch.setattr(v,'runtime',lambda:SimpleNamespace(gpu_slot=gpu_inference_slot))
    REAL_COVERAGE()


def test_private_diagnostic_write_failure_cannot_leave_request_barrier_reserved(rig,monkeypatch):
    session,_=take(rig)
    monkeypatch.setattr(e.runtime,'Student1Extractor',lambda **kw:lambda *a:(_ for _ in ()).throw(RuntimeError('CPU refusal')))
    original=rig.store.save
    def save(name,value):
        if name=='OUTCOME.json':raise OSError('CPU full private evidence disk')
        return original(name,value)
    monkeypatch.setattr(rig.store,'save',save)
    with pytest.raises(OSError):rig.store.execute(session)
    assert e._ACTIVE is None and rig.store.active is None and not LOCAL_LOCK.locked() and not _GPU_LOCK.locked()


def test_cleanup_exception_still_releases_research_request_reservation(rig,monkeypatch):
    session,_=take(rig)
    monkeypatch.setattr(e.runtime,'Student1Extractor',lambda **kw:lambda *a:(_ for _ in ()).throw(RuntimeError('CPU refusal')))
    monkeypatch.setattr(session,'cleanup_state',lambda:(_ for _ in ()).throw(RuntimeError('CPU cleanup metadata unavailable')))
    with pytest.raises(RuntimeError,match='cleanup metadata'):rig.store.execute(session)
    assert e._ACTIVE is None and rig.store.active is None


@pytest.mark.skipif(os.name!='nt',reason='Windows OwnedJob CPU-only cancellation proof')
def test_cancel_kills_only_actual_harmless_owned_worker_and_cleanup(rig,monkeypatch):
    import subprocess,sys
    from app.application.outfit_review.windows_job import OwnedJob
    monkeypatch.setattr(e.psutil,'Process',REAL_PROCESS)
    session,auth=take(rig)
    proc=None;observed=[];ready=rig.tmp/'cpu-cancel-ready.json'
    code='import os,json,sys;from pathlib import Path;Path(sys.argv[1]).write_text(json.dumps(os.getpid()));sys.stdin.readline()'
    with OwnedJob() as job:
        try:
            proc=subprocess.Popen([sys.executable,'-c',code,str(ready)],
                stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=12,text=True)
            job.attach(proc.pid);job.resume(proc.pid)
            deadline=time.monotonic()+5
            while not ready.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.02)
            assert ready.exists(),'Harmless interpreter must finish startup before testing cancellation'
            tasks=[REAL_PROCESS(proc.pid),*REAL_PROCESS(proc.pid).children(recursive=True)]
            assert all(job.owns(p.pid,p.create_time()) for p in tasks)
            assert job.owns(json.loads(ready.read_text()))
            observed=tasks;session.observed={p.pid:p.create_time() for p in tasks}
            guard=g.Guard(rig.tmp,rig.snapshot['backend']);guard.proc=proc;session.guard=guard
            assert rig.store.cancel('UNIT_ACCOUNT',auth['experiment_id'],auth['token'])['state']=='cancelling'
            proc.wait(timeout=5)
        finally:
            if proc is not None and proc.stdin is not None:proc.stdin.close()
    for task in observed:
        try:task.wait(timeout=5)
        except e.psutil.NoSuchProcess:pass
    assert session.cleanup_state()['verified']
    rig.store.release(session)

def test_changed_preparation_contexts_remain_refused_with_exact_inventory(rig,monkeypatch):
    preparation_probe(rig,monkeypatch)
    original=e.WindowsProbe
    class Changed(original):
        def inventory(self):
            if getattr(self,'seen',False):
                return {99,100}
            self.seen=True
            return {99}
    monkeypatch.setattr(e,'WindowsProbe',Changed)
    with pytest.raises(RuntimeError,match='GPU context inventory changed') as caught:
        e.capture_snapshot()
    evidence=caught.value.preparation_diagnostics
    assert evidence['stage']=='gpu_context_inventory'
    assert evidence['added_contexts']==[100]
    assert evidence['removed_contexts']==[]
    assert evidence['actual_contexts']==[99,100]
    assert evidence['model_execution'] is False
