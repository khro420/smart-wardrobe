"""StageA2 CPU mocks ONLY. Native execution/network/model rendering are forbidden."""
from contextlib import contextmanager
from dataclasses import replace, FrozenInstanceError
from hashlib import sha256
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
import importlib.util
import json
import pytest

FILE=Path(__file__).parents[1]/'scripts/outfit_review_qwen35_adapter.py'
SPEC=importlib.util.spec_from_file_location('candidate_adapter',FILE)
a=importlib.util.module_from_spec(SPEC)
import sys
sys.modules[SPEC.name]=a;SPEC.loader.exec_module(a)


@pytest.fixture(autouse=True)
def no_real_execution(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('Native execution/network attempted during CPU-only tests')
    monkeypatch.setattr(a.subprocess,'Popen',forbidden)
    monkeypatch.setattr(a.urllib.request,'urlopen',forbidden)


def approval(mode='feedback'):
    return dict(stage='A',model='qwen35_2b',games_closed=True,maximum_calls=2,cases=['R01','A01'],mode=mode,experiment_id='MockCPUOnly')


class Harness:
    def __init__(self,tmp_path,*,failure=None):
        self.events=[];self.failure=failure;self.alive=True;self.posts=0;self.spawns=0;self.rows=[]
        self.model=tmp_path/'candidate.gguf';self.model.write_bytes(b'CPU_MOCK_NOT_A_MODEL')
        self.exe=tmp_path/'not_executable.txt';self.exe.write_text('CPU MOCK')
        self.folder=tmp_path/'evidence';self.lease=tmp_path/'locks/evaluation.lock';self.clock_value=0
        owner=self
        class Proc:
            pid=700000
            def poll(self):return None if owner.alive else 0
            def terminate(self):owner.events.append('terminate');owner.alive=False
            def wait(self,timeout):owner.events.append('wait');return 0
            def kill(self):owner.events.append('kill');owner.alive=False
        self.proc=Proc()
        class Guard:
            free_gpu=4000;lock=RLock()
            def safe(self):
                owner.events.append('safe')
                if owner.failure=='safety':raise RuntimeError('MOCK safety stop')
            def attach(self,p):owner.events.append('guard_attach')
        class Job:
            def attach(self,pid):
                owner.events.append('job_attach')
                if owner.failure=='job_attach':raise OSError('MOCK job attach failure')
            def resume(self,pid):
                assert 'job_attach' in owner.events
                owner.events.append('job_resume')
        self.guard=Guard();self.job=Job()
        @contextmanager
        def scope(*args,**kw):
            owner.events.append('scope_enter')
            if owner.failure=='preflight':raise RuntimeError('MOCK preload shortfall')
            try:yield owner.guard,owner.job,dict(available_ram_gib=8.5,gpu_free_mib=4000,consecutive_quiet_activity_samples=5)
            finally:
                owner.events.append('scope_exit')
                if owner.failure=='scope_exit':raise RuntimeError('MOCK late guard exit failure')
        self.scope=scope
        class Monitor:
            def __init__(self,*args):self.lock=RLock();self.worker=None;self.rows=[]
            def sample(self,stage=None):
                row=dict(stage=stage,available_ram_gib=8.5 if stage=='before_loading' else 6.5,
                         commit_headroom_gib=12,system_commit_used_gib=13,
                         worker_peak_working_set_gib=1.9,worker_peak_private_commit_gib=1.5)
                if owner.failure=='ram_after_gate' and stage=='before_loading':row['available_ram_gib']=7.9
                self.rows.append(row);owner.rows.append(row)
                if owner.failure=='cleanup_telemetry' and stage=='cleanup':raise RuntimeError('MOCK telemetry failure')
                return row
            def __enter__(self):self.sample('before_loading');return self
            def __exit__(self,*args):owner.events.append('monitor_exit')
        self.monitor=Monitor
    def verify(self,*args):
        return dict(model_sha256=a.MODEL_SHA,runtime_sha256=a.NATIVE_SHA,model_stat=[self.model.stat().st_size,self.model.stat().st_mtime_ns])
    def spawn(self,cmd,**kwargs):
        self.spawns+=1;self.events.append('spawn')
        assert kwargs['creationflags']==0x0000000C
        assert '--mmproj' not in cmd and cmd[cmd.index('--gpu-layers')+1]=='all'
        return self.proc
    def worker(self,pid):return SimpleNamespace(pid=pid,cpu_percent=lambda:0,children=lambda recursive:[])
    def http(self,proc,port,folder,guard):
        def call(endpoint,body=None,timeout=5):
            self.events.append(endpoint)
            if endpoint=='/health':return dict(status='ok')
            if endpoint=='/apply-template':
                if self.failure=='template':return dict(prompt='WRONG MOCK TEMPLATE')
                return dict(prompt='MOCK_NOT_EXECUTED<|im_start|>assistant\n<think>\n\n</think>\n\n')
            if endpoint=='/tokenize':return dict(tokens=[1]* (4000 if self.failure=='budget' else 1000))
            assert endpoint=='/v1/chat/completions'
            self.posts+=1
            assert body['max_tokens']==384 and body['chat_template_kwargs']=={'enable_thinking':False}
            if self.failure=='http':raise OSError('MOCK HTTP failure')
            return dict(choices=[dict(finish_reason='length' if self.failure=='truncated' else 'stop',message=dict(content='CPU fixture text,not real model feedback.'))],usage=dict(completion_tokens=8))
        return call
    def clock(self):self.clock_value+=1;return self.clock_value
    def run(self,mode='feedback',case='R01',**changes):
        kw=dict(_scope=self.scope,_verify=self.verify,_spawn=self.spawn,_http=self.http,_monitor=self.monitor,
            _workers=lambda:[],_jobs=lambda:dict(processing=0),_foreground=lambda:True,_identity=lambda pid:dict(pid=pid),
            _worker_process=self.worker,_lock_path=self.lease,_clock=self.clock,_sleep=lambda n:None,
            model=self.model,executable=self.exe,backend_pid=123)
        kw.update(changes)
        return a.run_once(case,self.folder,approval(mode),**kw)


def test_candidate_configuration_and_provenance_are_separate_from_production():
    p=a.prepare('R01');c=p['candidate'];cmd=p['proposed_command_port_placeholder']
    assert c['weights_sha256']==a.MODEL_SHA and c['model']=='Qwen3.5-2B' and c['architecture']=='qwen35'
    assert c['bytes']==1280835840 and c['layers']==24 and c['projector'] is None
    assert p['runtime']['sha256']==a.NATIVE_SHA
    assert '--mmproj' not in cmd and '--model-url' not in cmd and '-hf' not in cmd
    for key,value in [('--ctx-size','4096'),('--threads','4'),('--batch-size','128'),('--ubatch-size','128'),('--gpu-layers','all'),('--cache-ram','0'),('--fit','off'),('--reasoning','off')]:
        assert cmd[cmd.index(key)+1]==value
    assert json.loads(cmd[cmd.index('--chat-template-kwargs')+1])=={'enable_thinking':False}
    assert 'Qwen3VL-4B' not in json.dumps(p)


@pytest.mark.parametrize('case',['R01','A01','W01','M01','U01','S01'])
def test_all_six_prepared_fixtures_and_messages_remain_exact(case):
    assert a.prepare(case)['plan']==a.pilot.plan(case)


@pytest.mark.parametrize('bad',['size','model_hash','runtime_hash'])
def test_artifact_verification_rejects_substitution_without_model_execution(bad,monkeypatch):
    class File:
        def __init__(self,name):self.name=name
        def stat(self):return SimpleNamespace(st_size=(1 if bad=='size' else a.MODEL_BYTES),st_mtime_ns=1)
    model,exe=File('model'),File('runtime')
    monkeypatch.setattr(a,'hash_file',lambda f:('0'*64 if (bad=='model_hash' and f is model) or (bad=='runtime_hash' and f is exe) else a.MODEL_SHA if f is model else a.NATIVE_SHA))
    with pytest.raises(ValueError):a.verify_artifacts(model,exe)


def test_cpu_raw_byte_hashing_is_not_a_model_loader(tmp_path):
    f=tmp_path/'inert.bin';f.write_bytes(b'not executable or model tensors')
    assert a.hash_file(f)==sha256(f.read_bytes()).hexdigest()


def test_temporary_profile_and_old_production_floors_are_isolated():
    from app.application.outfit_review import guard
    assert guard.RAM_FLOOR==2*2**30 and guard.VRAM_FLOOR==512
    p=a.INITIAL_PROFILE
    assert p.preload_ram_gib==8 and p.preload_is_temporary and p.initial_free_vram_mib==3584
    assert p.runtime_ram_gib==2 and p.runtime_free_vram_mib==512
    with pytest.raises(FrozenInstanceError):p.preload_ram_gib=4
    with pytest.raises(ValueError):a.validate_profile(replace(p,preload_ram_gib=4))
    assert a.INITIAL_PROFILE.preload_ram_gib==8


@pytest.mark.parametrize('bad',['none','not_closed','wrong_model','no_mode','wrong_case'])
def test_approval_refusal_precedes_any_process_or_telemetry_initialization(tmp_path,bad):
    ap=approval();case='R01'
    if bad=='none':ap=None
    elif bad=='not_closed':ap['games_closed']=False
    elif bad=='wrong_model':ap['model']='qwen3vl4b'
    elif bad=='no_mode':ap.pop('mode')
    else:case='W01'
    with pytest.raises(PermissionError):a.run_once(case,tmp_path/'unused',ap)
    assert not (tmp_path/'unused').exists()


def test_mock_complete_workflow_records_correct_candidate_and_cleans_worker(tmp_path):
    h=Harness(tmp_path);r=h.run()
    assert h.spawns==h.posts==1 and not h.alive
    assert h.events.index('guard_attach')<h.events.index('/health')
    assert h.events.index('job_attach')<h.events.index('/health')
    assert h.events.count('/apply-template')==h.events.count('/tokenize')==1
    assert h.events.index('terminate')<h.events.index('monitor_exit')<h.events.index('scope_exit')
    assert r['provenance']['candidate']['model']=='Qwen3.5-2B'
    assert r['feedback']['publication'] is False and not r['feedback']['scoring_performed']
    assert r['execution_backend']=='INJECTED_CPU_TEST_HOOKS' and r['human_responsive'] is None
    assert r['inference_performed'] and not h.lease.exists()
    assert (h.folder/'FULL_RESPONSE.json').exists() and (h.folder/'TELEMETRY_SUMMARY.json').exists()


def test_mock_loading_only_never_renders_tokenizes_or_generates(tmp_path):
    h=Harness(tmp_path);r=h.run('load-only')
    assert h.spawns==1 and h.posts==0 and not r['inference_performed']
    assert '/apply-template' not in h.events and '/tokenize' not in h.events and not h.alive


@pytest.mark.parametrize('failure',['job_attach','template','budget','http','cleanup_telemetry','scope_exit'])
def test_failures_always_cleanup_without_second_spawn_or_generation(tmp_path,failure):
    h=Harness(tmp_path,failure=failure)
    with pytest.raises((ValueError,OSError,RuntimeError)):h.run()
    assert h.spawns==1 and h.posts<=1 and not h.alive and not h.lease.exists()
    assert (h.folder/'FAILURE.json').exists()
    assert not (h.folder/'RESULT.json').exists()


def test_resource_refusal_happens_before_native_spawn(tmp_path):
    h=Harness(tmp_path,failure='preflight')
    with pytest.raises(RuntimeError):h.run()
    assert h.spawns==0 and h.posts==0 and (h.folder/'FAILURE.json').exists()


def test_truncated_response_remains_failure_evidence_without_retry(tmp_path):
    h=Harness(tmp_path,failure='truncated');r=h.run()
    assert not r['feedback']['complete'] and r['feedback']['finish_reason']=='length'
    assert h.spawns==h.posts==1 and not r['feedback']['publication']


def test_same_experiment_cannot_repeat_in_another_folder(tmp_path):
    h=Harness(tmp_path);h.run()
    h.folder=tmp_path/'another-output'
    with pytest.raises(FileExistsError):h.run()
    assert h.spawns==h.posts==1


def test_concurrent_model_lease_is_never_removed_or_overwritten(tmp_path):
    h=Harness(tmp_path);h.lease.parent.mkdir();h.lease.write_text('other-owned-process')
    with pytest.raises(FileExistsError):h.run()
    assert h.spawns==0 and h.lease.read_text()=='other-owned-process'


def test_thread_lock_prevents_a_concurrent_test_before_hooks(tmp_path):
    a.LOCAL_LOCK.acquire()
    try:
        with pytest.raises(RuntimeError):a.run_once('R01',tmp_path/'x',approval())
    finally:a.LOCAL_LOCK.release()


def test_monitor_runtime_floors_and_foreground_probes_abort_only_owned_worker(tmp_path):
    class G:
        free_gpu=4000
    class W:
        pid=1
        def children(self,recursive):return []
    values=dict(available_ram_gib=6,commit_headroom_gib=10)
    m=a.Monitor(tmp_path,G(),lambda:[1],sampler=lambda w:dict(values),probe=lambda:dict(available=True,responded=True))
    m.worker=W();m.sample('inference')
    values['available_ram_gib']=1.99
    with pytest.raises(RuntimeError,match='2GiB'):m.sample()
    values['available_ram_gib']=6;values['commit_headroom_gib']=1.99
    with pytest.raises(RuntimeError,match='2GiB'):m.sample()
    values['commit_headroom_gib']=10;m.worker_list=lambda:[1,2]
    with pytest.raises(RuntimeError,match='Another model'):m.sample()
    m.worker_list=lambda:[1];m.probe=lambda:dict(available=True,responded=False)
    m.sample(foreground=True);m.sample(foreground=True)
    with pytest.raises(RuntimeError,match='unresponsive'):m.sample(foreground=True)
    m.probe=lambda:dict(available=False)
    with pytest.raises(RuntimeError,match='unavailable'):m.sample(foreground=True)


def test_memory_summary_does_not_add_overlapping_measurements_and_keeps_cleanup():
    rows=[dict(stage='before_loading',available_ram_gib=8.5,commit_headroom_gib=14,system_commit_used_gib=10),
          dict(stage='after_loading',available_ram_gib=7,commit_headroom_gib=12,system_commit_used_gib=12,worker_peak_working_set_gib=1.8,worker_peak_private_commit_gib=1.4),
          dict(stage='inference',available_ram_gib=6.5,commit_headroom_gib=11,system_commit_used_gib=13,worker_peak_working_set_gib=1.9,worker_peak_private_commit_gib=1.5),
          dict(stage='after_cleanup',available_ram_gib=8.2,commit_headroom_gib=13.8,system_commit_used_gib=10.2)]
    s=a.summarize(rows)
    assert s['peak_worker_working_set_gib']==1.9 and s['peak_worker_private_commit_gib']==1.5
    assert s['min_inference_ram_gib']==6.5 and s['after_cleanup']['available_ram_gib']==8.2
    runs=[dict(completed=True,inference_performed=True,safety_passed=True,human_responsive=True,telemetry=s)]*2
    result=a.threshold_proposal(runs)
    assert result['suggested_preload_gib']==5 and not result['policy_changed'] and result['separate_approval_required']
    assert a.INITIAL_PROFILE.preload_ram_gib==8
    assert a.threshold_proposal(runs[:1])['suggested_preload_gib'] is None
    runs[1]=dict(runs[1],human_responsive=None)
    assert a.threshold_proposal(runs)['status']=='INSUFFICIENT_EVIDENCE'
    runs[1]=dict(runs[0],inference_performed=False)
    assert a.threshold_proposal(runs)['status']=='INSUFFICIENT_EVIDENCE'


@pytest.mark.parametrize('resource',['ram','vram'])
def test_changed_resources_after_preflight_still_prevent_any_spawn(tmp_path,resource):
    h=Harness(tmp_path,failure='ram_after_gate' if resource=='ram' else None)
    if resource=='vram':h.guard.free_gpu=3500
    with pytest.raises(RuntimeError,match='preload resources'):h.run()
    assert h.spawns==h.posts==0


def test_native_transport_retains_exact_bytes_and_checks_worker_ownership(tmp_path,monkeypatch):
    import psutil
    calls=[]
    class G:
        def safe(self):calls.append('safe')
    monkeypatch.setattr(psutil,'Process',lambda pid:SimpleNamespace(children=lambda recursive:[]))
    listener=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=49999),pid=1234)
    monkeypatch.setattr(psutil,'net_connections',lambda kind:[listener])
    raw=b'{"choices": [{"message": {"content": "MOCK ONLY"}}]}'
    class Response:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def read(self,n):return raw
    def mock_open(request,timeout):calls.append(request.full_url);return Response()
    monkeypatch.setattr(a.urllib.request,'urlopen',mock_open)
    http=a.NativeHTTP(SimpleNamespace(pid=1234),49999,tmp_path,G())
    r=http('/v1/chat/completions',{'max_tokens':384})
    assert r['choices'][0]['message']['content']=='MOCK ONLY'
    assert (tmp_path/'v1_chat_completions_RAW.bin').read_bytes()==raw
    listener.pid=5678
    with pytest.raises(OSError,match='not owned'):http('/v1/chat/completions',{})
    assert calls.count('http://127.0.0.1:49999/v1/chat/completions')==1
