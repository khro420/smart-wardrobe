"""E18.6: existing near-idle policy, capacity consistency and synchronous vetoes.

CPU-only fixtures; no worker, model, GPU call or live data access.
"""
from types import SimpleNamespace
import time

import pytest

from app.application.outfit_review import guard as g,readiness as ready,preload_policy as budgets
from tests.test_outfit_review_readiness import rig


def snapshot(tmp_path,free=4076):
    guard=g.Guard(tmp_path,dict(pid=42,created=1.,children={}))
    guard.policy.quiet=5;guard.free_gpu=free
    guard.gpu_last=guard.activity_last=guard.jobs_last=time.monotonic()
    return guard


@pytest.mark.parametrize('ram,free,expected',[
    (8,512,True),(8.68,4076,True),(7.99,4076,False),(1.99,4076,False),
    (8.68,511,False),(8.68,0,False),(float('nan'),4076,False),
    (8.68,float('nan'),False),(8.68,None,False),(8.68,True,False),
])
def test_readiness_and_actual_preflight_agree_on_capacity(rig,tmp_path,ram,free,expected):
    rig.update(ram=ram,free=free)
    assert ready.check()['ready'] is expected
    guard=snapshot(tmp_path,free)
    if expected:
        result=guard.preflight()
        assert result['gpu_free_mib']==free and result['available_ram_gib']==ram
    else:
        with pytest.raises(RuntimeError):guard.preflight()


@pytest.mark.parametrize('ram,free',[(9,511),(1.99,4076),(float('nan'),4076),(9,None),(9,float('nan'))])
def test_runtime_calls_veto_resources_before_background_sampler_can_abort(tmp_path,monkeypatch,ram,free):
    guard=snapshot(tmp_path,free)
    monkeypatch.setattr(g.psutil,'virtual_memory',lambda:SimpleNamespace(available=ram*2**30))
    assert guard.unsafe is None
    with pytest.raises(RuntimeError):guard.safe()


@pytest.mark.parametrize('stamp',[None,float('nan'),float('inf'),True,'unreadable'])
def test_unknown_timestamps_cannot_establish_fresh_monitoring(tmp_path,stamp):
    guard=snapshot(tmp_path);guard.gpu_last=stamp
    with pytest.raises(RuntimeError,match='fresh measurements'):guard.safe()


def test_future_telemetry_is_not_treated_as_fresh(tmp_path):
    guard=snapshot(tmp_path);guard.activity_last=time.monotonic()+10
    with pytest.raises(RuntimeError,match='fresh measurements'):guard.safe()


def test_lost_quietness_during_preflight_is_not_a_five_interval_admission(tmp_path,monkeypatch):
    guard=snapshot(tmp_path);calls=[]
    def memory():
        calls.append(1)
        if len(calls)==2:guard.policy.quiet=0
        return SimpleNamespace(available=9*2**30)
    monkeypatch.setattr(g.psutil,'virtual_memory',memory)
    with pytest.raises(RuntimeError,match='Quiet GPU activity'):guard.preflight()


@pytest.mark.parametrize('engine',['3d','compute_0','copy','videodecode'])
def test_desktop_and_compute_activity_still_use_the_same_existing_limit(rig,tmp_path,engine):
    # Engine/process names are not evidence of safe workload purpose.
    rig['gpu']=.18
    result=ready.check()
    assert result['ready'] is False and result['status']=='gpu_activity'
    guard=snapshot(tmp_path)
    frame=dict(version='gpu-engine-activity-1.1.0',time=time.time(),global_valid=True,global_counter_count=1,
        requested_ids=[42],observed_gpu_pids=[42],counter_count=1,
        samples=[dict(instance='pid_42_luid_0_engtype_'+engine,status=0,percent=.18)])
    guard.observe_activity(frame);guard.observe_activity(frame)
    with pytest.raises(RuntimeError,match='GPU-engine activity'):guard.preflight()
    assert guard.policy.quiet==0 and g.ACTIVITY_EPSILON==.1 and g.QUIET==5 and g.SUSTAINED==2
    assert guard.preload_policy is budgets.PRODUCTION


def test_thresholds_and_no_production_student1_coexistence_switch():
    assert (g.RAM_FLOOR,g.VRAM_FLOOR,g.ACTIVITY_EPSILON,g.QUIET)==(2*2**30,512,.1,5)
    assert budgets.PRODUCTION.ram_gib==8
