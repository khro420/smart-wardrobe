"""E18.2 process/engine evidence and unchanged safety decisions, CPU only."""
from copy import deepcopy
from types import SimpleNamespace
import time

import pytest

from app.application.outfit_review import guard as g
from app.development.outfit_review_pilot import analysis
from tests.test_outfit_review_student1_evidence import no_execution


def monitor(tmp_path):
    return g.Guard(tmp_path,dict(pid=42,created=1.0,exe='CPU_TEST_BACKEND',children={}),additional_activity={99:2.0})


def reading(pid=99,percent=2.0,engine='3d',stamp=100):
    samples=[] if pid is None else [dict(instance=f'pid_{pid}_luid_0x00000000_0x00000001_phys_0_eng_0_engtype_{engine}',status=0,percent=percent)]
    return dict(version='gpu-engine-activity-1.1.0',global_valid=True,global_counter_count=3,time=stamp,
        requested_ids=[42,99],observed_gpu_pids=[] if pid is None else [pid],counter_count=len(samples),samples=samples)


def test_external_graphics_are_not_falsely_attributed_to_backend_but_still_stop(tmp_path):
    guard=monitor(tmp_path)
    guard.observe_activity(reading(stamp=100),100)
    assert guard.unsafe is None
    guard.observe_activity(reading(stamp=101),101)
    assert guard.unsafe['reason'].startswith('Sustained external GPU-engine activity')
    assert 'Sustained backend GPU-engine' not in guard.unsafe['reason']
    evidence=guard.diagnostics()
    assert evidence['thresholds']['activity_percent']==.1
    assert evidence['thresholds']['sustained_intervals']==2 and evidence['thresholds']['quiet_intervals']==5
    assert evidence['safety_stop']['owned_pid'] is None
    assert [r['sample_time'] for r in evidence['safety_stop']['activity_at_stop']]==[100,101]
    assert all(r['samples'][0]['scope']=='external' and r['samples'][0]['engine_type']=='3d' for r in evidence['activity'])
    assert evidence['backend_identity']['created']==1.0 and evidence['external_gpu_contexts']=={99:2.0}


@pytest.mark.parametrize('engine',['Compute_0','3d','copy','VideoDecode','unknown'])
def test_real_backend_activity_remains_blocking_for_every_engine_type(tmp_path,engine):
    guard=monitor(tmp_path)
    for stamp in (100,101):guard.observe_activity(reading(pid=42,engine=engine,stamp=stamp),stamp)
    assert guard.unsafe['reason'].startswith('Sustained backend GPU-engine activity')
    assert guard.diagnostics()['activity'][-1]['samples'][0]['scope']=='backend'


def test_mixed_external_and_backend_activity_is_reported_as_mixed(tmp_path):
    guard=monitor(tmp_path)
    guard.observe_activity(reading(pid=42),100)
    guard.observe_activity(reading(pid=99,stamp=101),101)
    assert guard.unsafe['reason'].startswith('Sustained backend/external GPU-engine activity')


def test_child_activity_keeps_correct_backend_process_scope(tmp_path):
    guard=monitor(tmp_path);guard.identity['children']={'43':1.5}
    for stamp in (100,101):
        value=reading(pid=43,engine='Compute_0',stamp=stamp);value['requested_ids'].append(43)
        guard.observe_activity(value,stamp)
    assert guard.unsafe['reason'].startswith('Sustained backend GPU-engine activity')
    assert guard.diagnostics()['activity'][-1]['samples'][0]['scope']=='backend_child'


def quiet(guard):
    for stamp in range(100,105):guard.observe_activity(reading(pid=None,stamp=stamp),stamp)
    guard.gpu_last=time.monotonic();guard.free_gpu=4096
    guard.observe_jobs(dict(processing_jobs=0,visualisations=0,group_visualisations=0))


def test_valid_idle_context_requires_all_five_quiet_intervals_before_admission(tmp_path,monkeypatch):
    guard=monitor(tmp_path);quiet(guard)
    monkeypatch.setattr(g.psutil,'virtual_memory',lambda:SimpleNamespace(available=8*2**30))
    assert guard.preflight()['consecutive_quiet_activity_samples']==5 and guard.unsafe is None


@pytest.mark.parametrize('change',[dict(time=97),dict(requested_ids=[42]),dict(global_valid=False),dict(counter_count=0),dict(observed_gpu_pids=[]),dict(samples=[])])
def test_stale_misattributed_or_missing_telemetry_still_fails_closed(tmp_path,change):
    guard=monitor(tmp_path);guard.observe_activity({**reading(),**change},100)
    assert guard.unsafe['reason']=='GPU activity measurement invalid or missing'
    assert guard.policy.quiet==0


def test_sustained_external_compute_still_blocks_without_an_allowlist(tmp_path):
    guard=monitor(tmp_path)
    for stamp in (100,101):guard.observe_activity(reading(engine='Compute_0',stamp=stamp),stamp)
    assert guard.unsafe['reason'].startswith('Sustained external GPU-engine activity')


@pytest.mark.parametrize('target',['backend','external','new_child'])
def test_pid_reuse_or_uncovered_child_is_not_accepted_as_quiet(tmp_path,monkeypatch,target):
    guard=monitor(tmp_path);guard.gpu=SimpleNamespace(pid=501);guard.activity_proc=SimpleNamespace(pid=502)
    child=SimpleNamespace(pid=80,parents=lambda:[],create_time=lambda:10.0)
    backend=SimpleNamespace(create_time=lambda:5.0 if target=='backend' else 1.0,
        children=lambda recursive: [child] if target=='new_child' else [])
    external=SimpleNamespace(create_time=lambda:5.0 if target=='external' else 2.0)
    monkeypatch.setattr(g.psutil,'Process',lambda pid:backend if pid==42 else external)
    with pytest.raises(RuntimeError,match='identity changed|coverage uncertain'):guard.verify_processes()


def test_owned_worker_and_monitor_descendants_do_not_become_external_jobs(tmp_path,monkeypatch):
    guard=monitor(tmp_path);guard.gpu=SimpleNamespace(pid=501);guard.activity_proc=SimpleNamespace(pid=502)
    guard.proc=SimpleNamespace(pid=700)
    own_child=SimpleNamespace(pid=701,create_time=lambda:3.0,parents=lambda:[SimpleNamespace(pid=700)])
    guard.monitor_job=SimpleNamespace(owns=lambda pid,created:pid==701 and created==3.0)
    backend=SimpleNamespace(create_time=lambda:1.0,children=lambda recursive:[own_child])
    external=SimpleNamespace(create_time=lambda:2.0)
    monkeypatch.setattr(g.psutil,'Process',lambda pid:backend if pid==42 else external)
    guard.verify_processes()


def test_ancestry_without_verified_job_does_not_exempt_a_child(tmp_path,monkeypatch):
    guard=monitor(tmp_path);guard.proc=SimpleNamespace(pid=700)
    child=SimpleNamespace(pid=701,create_time=lambda:3.0,parents=lambda:[SimpleNamespace(pid=700)])
    backend=SimpleNamespace(create_time=lambda:1.0,children=lambda recursive:[child])
    monkeypatch.setattr(g.psutil,'Process',lambda pid:backend)
    with pytest.raises(RuntimeError,match='coverage uncertain'):guard.verify_processes()


def test_student1_jobs_are_retained_and_still_refuse(tmp_path):
    guard=monitor(tmp_path);counts=dict(processing_jobs=1,visualisations=0,group_visualisations=0)
    guard.observe_jobs(counts)
    assert guard.unsafe['reason']=='Active Student1 processing/VTON job'
    assert guard.diagnostics()['safety_stop']['jobs_at_stop'][0]['counts']==counts


def test_preload_and_runtime_floors_are_unchanged(tmp_path,monkeypatch):
    guard=monitor(tmp_path);quiet(guard)
    monkeypatch.setattr(g.psutil,'virtual_memory',lambda:SimpleNamespace(available=8*2**30-1))
    with pytest.raises(RuntimeError,match='below8GiB'):guard.preflight()
    assert g.Policy.resources(2*2**30,512) is None
    assert g.Policy.resources(2*2**30-1,512) and g.Policy.resources(2*2**30,511)


def test_diagnostics_are_bounded_detached_and_json_hash_stable(tmp_path):
    guard=monitor(tmp_path)
    for stamp in range(100,120):guard.observe_activity(reading(pid=None,stamp=stamp),stamp)
    value=guard.diagnostics();assert len(value['activity'])==6
    record=analysis.packed(value)
    assert record['sha256']==analysis.engine().digest(record['data'])
    value['activity'][0]['valid']=False
    assert guard.diagnostics()['activity'][0]['valid'] is True


def test_helper_exit_is_recorded_before_cleanup_and_private_stderr_survives(tmp_path):
    guard=monitor(tmp_path)
    guard.gpu=SimpleNamespace(pid=501,poll=lambda:0,wait=lambda timeout:0)
    guard.activity_proc=SimpleNamespace(pid=502,poll=lambda:0,wait=lambda timeout:0)
    (tmp_path/'activity-helper-stderr.log').write_bytes(b'x'*4096+b'PRIVATE_HELPER_ERROR')
    guard.abort('GPU activity monitor ended')
    guard.__exit__(None,None,None)
    (tmp_path/'activity-helper-stderr.log').unlink()
    value=guard.diagnostics()
    assert value['safety_stop']['helpers_at_stop']['gpu_activity']==dict(pid=502,exit_code=0)
    assert len(value['activity_helper_stderr_tail'].encode())<=2048
    assert value['activity_helper_stderr_tail'].endswith('PRIVATE_HELPER_ERROR')
    assert analysis.packed(value)['data']==g.json.loads(g.json.dumps(value))


@pytest.mark.parametrize('field',['time','percent'])
def test_invalid_numeric_measurement_stays_a_refusal_and_can_be_retained(tmp_path,field):
    guard=monitor(tmp_path);value=reading()
    if field=='time':value['time']=float('nan')
    else:value['samples'][0]['percent']=float('nan')
    guard.observe_activity(value,100)
    assert guard.unsafe['reason']=='GPU activity measurement invalid or missing'
    record=analysis.packed(guard.diagnostics())
    assert record['sha256']==analysis.engine().digest(record['data'])
    assert guard.diagnostics()['activity'][0]['valid'] is False


def test_safety_failure_only_terminates_its_owned_worker(tmp_path):
    guard=monitor(tmp_path);calls=[]
    guard.proc=SimpleNamespace(pid=700,poll=lambda:None,terminate=lambda:calls.append('owned'))
    for stamp in (100,101):guard.observe_activity(reading(stamp=stamp),stamp)
    assert calls==['owned'] and guard.unsafe['owned_pid']==700
