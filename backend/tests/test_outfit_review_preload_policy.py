"""Actual guard/pilot/adapter integration with CPU-only clocks and process fakes."""
from dataclasses import asdict, replace, FrozenInstanceError
from types import SimpleNamespace
from pathlib import Path
import json
import pytest

from app.application.outfit_review import guard as g
from app.application.outfit_review import preload_policy as p
from tests import test_outfit_review_qwen35_adapter as legacy

a=legacy.a


def approval():
    return dict(stage='A',model='qwen35_2b',games_closed=True,maximum_calls=1,cases=['A01'],
        mode='feedback',experiment_id='MockA7Only',feedback_profile='source_separated_commentary_a4',
        resource_profile=p.OFFLINE_EXPERIMENTAL.name)


@pytest.fixture(autouse=True)
def forbid_native(monkeypatch):
    def forbidden(*args,**kw):pytest.fail('CPU-only policy tests cannot start a process or native HTTP')
    monkeypatch.setattr(a.subprocess,'Popen',forbidden)
    monkeypatch.setattr(a.urllib.request,'urlopen',forbidden)


@pytest.fixture
def rig(tmp_path,monkeypatch):
    r=SimpleNamespace(now=100.0,ram=7.6,commit=10,free=4000,calls=0,guards=[],
        offset=0,read_hook=None,wait_hook=None,elapsed_scale=1)
    monkeypatch.setattr(g.time,'monotonic',lambda:r.now)
    def memory():
        r.calls+=1
        if r.read_hook:r.read_hook()
        return dict(sampled_at=r.now+r.offset,available_ram_gib=r.ram,commit_headroom_gib=r.commit)
    monkeypatch.setattr(p,'memory_budget',memory)
    monkeypatch.setattr(g.psutil,'virtual_memory',lambda:SimpleNamespace(available=r.ram*2**30))
    class Stop:
        stopped=False
        def wait(self,seconds):
            r.now+=seconds*r.elapsed_scale
            for guard in r.guards:
                guard.gpu_last=guard.activity_last=guard.jobs_last=r.now
                guard.free_gpu=r.free
            if r.wait_hook:r.wait_hook()
            return self.stopped
        def set(self):self.stopped=True
        def is_set(self):return self.stopped
    def ready(guard):
        guard.stop=Stop();guard.policy.quiet=5
        guard.gpu_last=guard.activity_last=guard.jobs_last=r.now;guard.free_gpu=r.free
        r.guards.append(guard)
        return guard
    monkeypatch.setattr(g.Guard,'_start',ready)
    r.make=lambda policy=p.OFFLINE_EXPERIMENTAL:g.Guard.for_offline_qwen35(tmp_path,{'pid':123},
        preload_policy=policy,approval=approval() if policy==p.OFFLINE_EXPERIMENTAL else legacy.approval(),
        case='A01',candidate_sha=a.MODEL_SHA).__enter__()
    return r


def test_production_default_8gib_unchanged_and_never_reads_experimental_budget(tmp_path,rig):
    prod=g.Guard(tmp_path,{}).__enter__();rig.ram=8
    result=prod.preflight()
    assert result['available_ram_gib']==8 and 'resource_policy' not in result
    assert prod.preload_policy is p.PRODUCTION and rig.calls==0
    rig.ram=7.99
    with pytest.raises(RuntimeError,match='below8GiB'):prod.preflight()


def test_environment_cannot_select_offline_policy(tmp_path,rig,monkeypatch):
    monkeypatch.setenv('SMART_WARDROBE_PRELOAD_RAM_GIB','7')
    monkeypatch.setenv('SMART_WARDROBE_RESOURCE_PROFILE',p.OFFLINE_EXPERIMENTAL.name)
    assert g.Guard(tmp_path,{}).preload_policy is p.PRODUCTION


@pytest.mark.parametrize('policy',[p.OFFLINE_INITIAL,p.OFFLINE_EXPERIMENTAL])
def test_production_constructor_rejects_offline_policy(tmp_path,policy):
    with pytest.raises(PermissionError):g.Guard(tmp_path,{},preload_policy=policy)


@pytest.mark.parametrize('policy',[{},replace(p.OFFLINE_EXPERIMENTAL,ram_gib=6),
    replace(p.OFFLINE_EXPERIMENTAL,commit_gib=float('nan')),
    replace(p.OFFLINE_EXPERIMENTAL,stability_seconds=True),replace(p.PRODUCTION,commit_gib=False)])
def test_invalid_policy_values_fail_closed(tmp_path,policy):
    with pytest.raises((PermissionError,ValueError)):g.Guard(tmp_path,{},preload_policy=policy)


def test_experimental_profile_is_immutable_and_explicit():
    assert a.INITIAL_PROFILE.preload_ram_gib==8
    with pytest.raises(FrozenInstanceError):a.EXPERIMENTAL_PROFILE.preload_ram_gib=6
    assert a.selected_preload(a.EXPERIMENTAL_PROFILE)==p.OFFLINE_EXPERIMENTAL
    assert a.selected_preload(a.INITIAL_PROFILE)==p.OFFLINE_INITIAL


@pytest.mark.parametrize('change',[{'resource_profile':None},{'resource_profile':p.OFFLINE_INITIAL.name},
    {'games_closed':False},{'cases':['R01']},{'maximum_calls':2},{'model':'qwen3vl4b'},
    {'feedback_profile':'baseline_a3'}])
def test_old_or_mismatched_approval_cannot_select_experiment(tmp_path,change):
    ap={**approval(),**change}
    with pytest.raises(PermissionError):
        a.run_once('A01',tmp_path/'not-created',ap,profile=a.EXPERIMENTAL_PROFILE,
            feedback_profile='source_separated_commentary_a4')
    assert not (tmp_path/'not-created').exists()


def test_baseline_prompt_cannot_use_experimental_approval(tmp_path):
    with pytest.raises(PermissionError):a.run_once('A01',tmp_path/'x',approval(),profile=a.EXPERIMENTAL_PROFILE)


def test_shared_factory_rejects_wrong_candidate(tmp_path):
    with pytest.raises(PermissionError):g.Guard.for_offline_qwen35(tmp_path,{},preload_policy=p.OFFLINE_EXPERIMENTAL,
        approval=approval(),case='A01',candidate_sha='0'*64)


def test_ten_second_stability_window_accepts_exact_gates_once(rig):
    rig.ram=7;rig.commit=6;rig.free=3584
    guard=rig.make();record=guard.preflight()
    assert record['resource_policy']==asdict(p.OFFLINE_EXPERIMENTAL)
    assert len(record['memory_stability'])==11
    assert record['memory_stability'][-1]['sampled_at']-record['memory_stability'][0]['sampled_at']==10
    assert rig.now==110 and record['available_ram_gib']==7 and record['commit_headroom_gib']==6


@pytest.mark.parametrize('field,value',[('ram',6.99),('commit',5.99),('free',3583)])
def test_experimental_initial_budget_refusal_without_repeat_window(rig,field,value):
    setattr(rig,field,value);guard=rig.make()
    with pytest.raises(RuntimeError,match='below selected policy'):guard.preflight()
    assert rig.calls==1


def test_peak_to_final_drop_veto_without_restarting_window(rig):
    rig.ram=8
    def change():rig.ram=7.4
    rig.wait_hook=change;guard=rig.make()
    with pytest.raises(RuntimeError,match='Peak-to-final'):guard.preflight()
    assert rig.calls==11 and rig.now==110


def test_exact_half_gib_drop_is_permitted(rig):
    rig.ram=8;rig.wait_hook=lambda:setattr(rig,'ram',7.5)
    assert rig.make().preflight()['available_ram_gib']==7.5


@pytest.mark.parametrize('field,value',[('ram',6.9),('commit',5.9),('free',3500)])
def test_budget_deterioration_during_window_refuses(rig,field,value):
    rig.wait_hook=lambda:setattr(rig,field,value)
    guard=rig.make()
    # A GPU update is sampled on the following iteration of the mocked monitor.
    if field=='free':rig.wait_hook=lambda:(setattr(rig,'free',value),setattr(guard,'free_gpu',value))
    with pytest.raises(RuntimeError):guard.preflight()


@pytest.mark.parametrize('field,value',[('ram',None),('ram',float('nan')),('commit',float('inf')),('commit',-1),('offset',-2),('offset',0.01)])
def test_invalid_or_stale_telemetry_refuses(rig,field,value):
    setattr(rig,field,value)
    with pytest.raises(RuntimeError,match='telemetry'):rig.make().preflight()


def test_missing_samples_refuse(rig):
    rig.elapsed_scale=2
    with pytest.raises(RuntimeError,match='inconsistent'):rig.make().preflight()


@pytest.mark.parametrize('reason',['Sustained backend GPU-engine activity detected','Active Student1 processing/VTON job',
    'Cannot establish backend/job state','Backend PID identity changed'])
def test_guard_failure_during_stability_refuses(rig,reason):
    guard=rig.make();rig.wait_hook=lambda:guard.abort(reason)
    with pytest.raises(RuntimeError):guard.preflight()
    assert guard.unsafe['reason']==reason


def test_single_quiet_sample_cannot_admit(rig):
    guard=rig.make();guard.policy.quiet=1
    with pytest.raises(RuntimeError,match='Five valid quiet'):guard.preflight()
    assert rig.calls==0


def test_no_reusable_old_preflight(rig):
    guard=rig.make();record=guard.preflight();rig.now+=3.01
    with pytest.raises(RuntimeError,match='expired'):guard.recheck_preload(record)


def test_recheck_rejects_conflicting_policy_or_missing_window(rig):
    guard=rig.make();record=guard.preflight()
    with pytest.raises(RuntimeError,match='mismatch'):guard.recheck_preload({**record,'resource_policy':asdict(p.OFFLINE_INITIAL)})
    with pytest.raises(RuntimeError,match='Missing stability'):guard.recheck_preload({**record,'memory_stability':[]})


def test_preflight_to_spawn_rechecks_resources(rig):
    guard=rig.make();record=guard.preflight();rig.commit=5.9
    with pytest.raises(RuntimeError,match='commit'):guard.recheck_preload(record)


def test_post_window_stability_deterioration_refuses(rig):
    guard=rig.make();record=guard.preflight();rig.ram=7.05
    with pytest.raises(RuntimeError,match='deteriorated'):guard.recheck_preload(record)


def test_pilot_admission_checks_policy_and_unresolved_jobs(rig):
    guard=rig.make();record=guard.preflight();plan=a.prepare('A01')['plan']
    for jobs in ({}, {'processing_jobs':None,'visualisations':0,'group_visualisations':0}):
        with pytest.raises(ValueError):a.pilot.admission(plan,approval(),record,jobs=jobs,workers=[],foreground_ok=True,preload_policy=p.OFFLINE_EXPERIMENTAL)
    with pytest.raises(ValueError,match='differs'):a.pilot.admission(plan,approval(),{**record,'resource_policy':{}},jobs={},workers=[],foreground_ok=True,preload_policy=p.OFFLINE_EXPERIMENTAL)


def adapter_setup(tmp_path,rig,monkeypatch,*,before_loading=None):
    h=legacy.Harness(tmp_path);events=h.events
    class Job:
        def __enter__(self):events.append('owned_job_enter');return self
        def attach(self,pid):events.append('job_attach')
        def resume(self,pid):
            assert events[-1]=='job_attach'
            events.append('job_resume')
        def __exit__(self,*args):events.append('owned_job_exit')
    original_scope=a.pilot.guarded_scope
    def scope(*args,**kw):return original_scope(*args,**kw,job_factory=Job)
    def http(proc,port,folder,guard):
        def call(endpoint,body=None,timeout=5):
            if endpoint=='/health':return {'status':'ok'}
            if endpoint=='/apply-template':return {'prompt':'MOCK<|im_start|>assistant\n<think>\n\n</think>\n\n'}
            if endpoint=='/tokenize':return {'tokens':[1]*1000}
            assert endpoint=='/v1/chat/completions'
            h.posts+=1;assert body['max_tokens']==256
            return dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(dict(evidence_ids=['layer1'],insights=['CPU mock only: jacket over shirt.'],suggestion=None))))],usage=dict(completion_tokens=20))
        return call
    original_monitor=h.monitor
    class Monitor(original_monitor):
        def sample(self,stage=None):
            row=super().sample(stage)
            if stage=='loading' and before_loading:before_loading(h)
            return row
    monkeypatch.setattr(legacy,'approval',lambda mode:approval())
    jobs=lambda:dict(processing_jobs=0,visualisations=0,group_visualisations=0)
    return h,dict(profile=a.EXPERIMENTAL_PROFILE,feedback_profile='source_separated_commentary_a4',
        _scope=scope,_http=http,_jobs=jobs,_monitor=Monitor)


def test_actual_guard_pilot_adapter_integration_uses_same_policy_and_one_call(tmp_path,rig,monkeypatch):
    h,kw=adapter_setup(tmp_path,rig,monkeypatch);result=h.run(case='A01',**kw)
    prepared=json.loads((h.folder/'PREPARED.json').read_text())
    preflight=json.loads((h.folder/'PREFLIGHT.json').read_text())
    prespawn=json.loads((h.folder/'PRESPAWN_RESOURCES.json').read_text())
    assert prepared['resource_profile']['preload_ram_gib']==7
    assert preflight['resource_policy']==asdict(p.OFFLINE_EXPERIMENTAL)
    assert prespawn['commit_headroom_gib']>=6 and h.posts==h.spawns==1 and not h.alive
    assert result['execution_backend']=='INJECTED_CPU_TEST_HOOKS' and result['feedback']['publication'] is False
    assert h.events.index('job_attach')<h.events.index('terminate')<h.events.index('owned_job_exit')


@pytest.mark.parametrize('failure',['ram','commit','ownership','jobs','concurrent','gpu'])
def test_actual_adapter_fresh_checks_prevent_spawn(tmp_path,rig,monkeypatch,failure):
    def degrade(h):
        if failure=='ram':rig.ram=6.9
        elif failure=='commit':rig.commit=5.9
        elif failure=='gpu':rig.guards[0].free_gpu=3500
    h,kw=adapter_setup(tmp_path,rig,monkeypatch,before_loading=degrade)
    if failure=='ownership':kw['_identity']=lambda pid:dict(pid=pid,changed=bool(rig.calls))
    elif failure=='jobs':kw['_jobs']=lambda:dict(processing_jobs=int(rig.calls>12),visualisations=0,group_visualisations=0)
    elif failure=='concurrent':kw['_workers']=lambda:[999] if rig.calls>12 else []
    with pytest.raises((ValueError,RuntimeError)):h.run(case='A01',**kw)
    assert h.spawns==h.posts==0 and not (h.folder/'RESULT.json').exists()


def test_cleanup_error_is_retained_without_retry_or_success(tmp_path,rig,monkeypatch):
    h,kw=adapter_setup(tmp_path,rig,monkeypatch)
    h.proc.wait=lambda timeout:(_ for _ in ()).throw(RuntimeError('MOCK cleanup failure'))
    with pytest.raises(RuntimeError,match='cleanup'):h.run(case='A01',**kw)
    failure=json.loads((h.folder/'FAILURE.json').read_text())
    assert failure['cleanup_failure'] and h.spawns==h.posts==1 and not (h.folder/'RESULT.json').exists()


def test_runtime_floors_terminate_only_attached_mock_worker(tmp_path,rig):
    owned=SimpleNamespace(pid=700001,poll=lambda:None,terminate=lambda:called.append('owned'))
    called=[];guard=rig.make();guard.attach(owned)
    assert g.Policy.resources(2*2**30,512) is None
    assert g.Policy.resources(2*2**30-1,512) and g.Policy.resources(2*2**30,511)
    guard.abort(g.Policy.resources(2*2**30-1,512));assert called==['owned']
    for field,value in (('available_ram_gib',1.99),('commit_headroom_gib',1.99),('commit_headroom_gib',float('nan'))):
        values=dict(available_ram_gib=3,commit_headroom_gib=3);values[field]=value
        monitor=a.Monitor(tmp_path,SimpleNamespace(free_gpu=512),lambda:[],sampler=lambda worker:values)
        with pytest.raises(RuntimeError):monitor.sample('inference')


def test_prompt_model_and_generation_settings_unchanged():
    old=a.prepare_for_profile('A01','source_separated_commentary_a4')
    new=a.prepare_for_profile('A01','source_separated_commentary_a4',profile=a.EXPERIMENTAL_PROFILE)
    assert {k:v for k,v in new['plan'].items() if k!='prerequisites'}=={k:v for k,v in old['plan'].items() if k!='prerequisites'}
    assert new['plan']['prerequisites']['preload_ram_gib']==7 and new['candidate']==old['candidate']
    assert new['proposed_command_port_placeholder']==old['proposed_command_port_placeholder']


def test_conflicting_plan_prerequisites_cannot_select_experiment(rig):
    record=rig.make().preflight();plan=a.prepare('A01')['plan']
    with pytest.raises(ValueError,match='prerequisites conflict'):
        a.pilot.admission(plan,approval(),record,jobs=dict(processing_jobs=0,visualisations=0,group_visualisations=0),
            workers=[],foreground_ok=True,preload_policy=p.OFFLINE_EXPERIMENTAL)


def test_closed_guard_cannot_reuse_recent_admission(rig):
    guard=rig.make();record=guard.preflight();guard.stop.set()
    with pytest.raises(RuntimeError,match='stopped'):guard.recheck_preload(record)


@pytest.mark.parametrize('free',[511,None,float('nan')])
def test_independent_candidate_monitor_runtime_vram_failure(tmp_path,free):
    monitor=a.Monitor(tmp_path,SimpleNamespace(free_gpu=free),lambda:[],
        sampler=lambda worker:dict(available_ram_gib=3,commit_headroom_gib=3))
    with pytest.raises(RuntimeError,match='VRAM'):monitor.sample('inference')


def test_cleanup_requires_verified_worker_exit():
    from unittest.mock import Mock
    worker=Mock();worker.poll.return_value=None
    with pytest.raises(RuntimeError,match='cleanup'):a._cleanup(worker)
    worker.terminate.assert_called_once();worker.kill.assert_not_called()


def test_contradictory_windows_memory_telemetry_fails(monkeypatch):
    def read(pointer):
        m=pointer._obj;m.total_phys=10;m.avail_phys=11;m.total_commit=20;m.avail_commit=10
        return 1
    monkeypatch.setattr(p.ctypes,'windll',SimpleNamespace(kernel32=SimpleNamespace(GlobalMemoryStatusEx=read)))
    # Use the unmocked Windows-read function; no model/process or allocation.
    with pytest.raises(ValueError,match='Contradictory'):p.memory_budget()
