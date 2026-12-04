"""Normal authenticated UI execution scope; synthetic CPU data, no AI runs."""
from copy import deepcopy
from pathlib import Path
import json
import os
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.concurrency import run_in_threadpool

from app.application.outfit_review import student1_review_execution as r,guard as g
from app.development import student1_desktop_experiment as shared
from app.application.outfit_review.runtime import LOCAL_LOCK
from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
from tests.test_student1_desktop_experiment import rig,frame


@pytest.fixture
def normal(rig,monkeypatch):
    monkeypatch.setenv(r.ENVIRONMENT,r.PROFILE)
    monkeypatch.setattr(r,'WindowsProbe',shared.WindowsProbe)
    monkeypatch.setattr(shared,'_IN_FLIGHT',1)
    token=shared.CURRENT_GPU_REQUEST.set(object())
    try:yield rig
    finally:
        shared.CURRENT_GPU_REQUEST.reset(token);shared._ACTIVE=None


def create(normal):return r.ReviewRun({'model_sha256':shared.WEIGHTS_SHA},normal.tmp/'private-logs')


def test_normal_scope_requires_request_coordination_and_no_research_approval(normal):
    run=create(normal)
    assert not (normal.root/'AUTHORIZATION.json').exists()
    with pytest.raises(PermissionError):g.Guard.for_student1_review(normal.tmp,normal.snapshot['backend'],run,monitor_job=None,additional_activity={99:2.})
    with LOCAL_LOCK,_GPU_LOCK,r.runtime.execution_lease():
        guard=g.Guard.for_student1_review(normal.tmp,normal.snapshot['backend'],run,monitor_job=None,additional_activity={99:2.})
        start=time.time()-4
        for i in range(5):guard.observe_activity(frame(normal,start+i,engine='3d'),start+i)
        guard.gpu_last=guard.jobs_last=time.monotonic();guard.free_gpu=4096
        assert guard.preflight()['experimental_policy']==run.VERSION
        assert guard.policy.quiet==0 and guard.unsafe is None
    run.release()
    assert shared._ACTIVE is None


@pytest.mark.parametrize('kind',['disabled','production','concurrent','missing_request'])
def test_normal_scope_cannot_activate_without_exact_local_permission(normal,monkeypatch,kind):
    if kind=='disabled':monkeypatch.delenv(r.ENVIRONMENT)
    if kind=='production':monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','production')
    if kind=='concurrent':monkeypatch.setattr(shared,'_IN_FLIGHT',2)
    if kind=='missing_request':shared.CURRENT_GPU_REQUEST.set(None)
    with pytest.raises((RuntimeError,PermissionError)):create(normal)
    assert shared._ACTIVE is None


def test_normal_snapshot_failure_releases_request_barrier(normal,monkeypatch):
    monkeypatch.setattr(shared,'capture_snapshot',lambda:(_ for _ in ()).throw(RuntimeError('monitor unavailable')))
    with pytest.raises(RuntimeError):create(normal)
    assert shared._ACTIVE is None


def test_review_restarts_complete_snapshot_after_gpu_process_exits(normal,monkeypatch):
    import psutil
    calls=[]
    def capture():
        calls.append(1)
        if len(calls)==1:
            error=psutil.NoSuchProcess(25640)
            error.preparation_diagnostics={'stage':'gpu_process_identity'}
            raise error
        return deepcopy(normal.snapshot)
    monkeypatch.setattr(shared,'capture_snapshot',capture)
    run=create(normal)
    assert len(calls)==2 and run.snapshot==normal.snapshot
    run.release()


def test_review_process_exit_retry_is_bounded_and_releases_barrier(normal,monkeypatch):
    import psutil
    calls=[]
    def capture():
        calls.append(1)
        error=psutil.NoSuchProcess(25640)
        error.preparation_diagnostics={'stage':'gpu_process_identity'}
        raise error
    monkeypatch.setattr(shared,'capture_snapshot',capture)
    with pytest.raises(psutil.NoSuchProcess):create(normal)
    assert len(calls)==r._SNAPSHOT_ATTEMPTS and shared._ACTIVE is None and not r._RUNS


def test_review_does_not_retry_other_monitoring_errors(normal,monkeypatch):
    import psutil
    calls=[]
    def capture():
        calls.append(1)
        error=psutil.NoSuchProcess(25640)
        error.preparation_diagnostics={'stage':'backend_identity'}
        raise error
    monkeypatch.setattr(shared,'capture_snapshot',capture)
    with pytest.raises(psutil.NoSuchProcess):create(normal)
    assert len(calls)==1 and shared._ACTIVE is None


def test_destination_failure_cannot_leave_coordination_reserved(normal,monkeypatch):
    monkeypatch.setattr(Path,'resolve',lambda self:(_ for _ in ()).throw(OSError('unavailable destination')))
    with pytest.raises(OSError,match='unavailable destination'):create(normal)
    assert shared._ACTIVE is None and not r._RUNS


def test_cancel_is_scoped_and_stops_only_its_owned_guard(normal):
    from types import SimpleNamespace
    run=create(normal);calls=[];run.guard=SimpleNamespace(abort=lambda reason:calls.append(reason))
    assert r.cancel(normal.tmp/'other-case')['state']=='not_running' and not calls
    assert r.cancel(run.destination)['state']=='cancelling' and calls==['User cancelled review extraction']
    with pytest.raises(RuntimeError,match='cancelled'):run.check(run.guard)
    run.release();assert shared._ACTIVE is None and r.cancel(run.destination)['state']=='not_running'


def test_cancel_before_worker_construction_is_not_lost(normal):
    marker=normal.tmp/'cancel-request.json';marker.write_text('{}')
    with pytest.raises(RuntimeError,match='cancelled'):create(normal)
    assert shared._ACTIVE is None and not r._RUNS


@pytest.mark.parametrize('kind',['compute','birth','context','jobs','invalid','stale'])
def test_normal_scope_preserves_refusals_and_ownership(normal,monkeypatch,kind):
    run=create(normal)
    with LOCAL_LOCK,_GPU_LOCK,r.runtime.execution_lease():
        guard=g.Guard.for_student1_review(normal.tmp,normal.snapshot['backend'],run,monitor_job=None,additional_activity={99:2.})
        if kind=='compute':guard.observe_activity(frame(normal,engine='Compute_0'));assert guard.unsafe
        elif kind=='invalid':value=frame(normal);value['global_valid']=False;guard.observe_activity(value);assert guard.unsafe
        elif kind=='stale':guard.observe_activity(frame(normal,stamp=time.time()-4));assert guard.unsafe
        else:
            if kind=='birth':monkeypatch.setattr(r.psutil,'Process',lambda pid: type('P',(),{'create_time':lambda self:999.})())
            if kind=='context':monkeypatch.setattr(r.WindowsProbe,'inventory',lambda self:{99,88})
            if kind=='jobs':monkeypatch.setattr(g,'job_counts',lambda:{'processing_jobs':1})
            with pytest.raises(RuntimeError):run.check(guard)
    run.release()


@pytest.mark.parametrize('ownership',['owned','foreign','unreadable'])
def test_context_changes_record_exact_private_inventory_and_proof(normal,monkeypatch,ownership):
    from types import SimpleNamespace
    run=create(normal)
    def owns(pid,created):
        assert (pid,created)==(88,2.)
        if ownership=='unreadable':raise RuntimeError('native ownership inaccessible')
        return ownership=='owned'
    with LOCAL_LOCK,_GPU_LOCK,r.runtime.execution_lease():
        guard=g.Guard.for_student1_review(normal.tmp,normal.snapshot['backend'],run,
            monitor_job=SimpleNamespace(owns=owns),additional_activity={99:2.})
        monkeypatch.setattr(r.WindowsProbe,'inventory',lambda self:{99,88})
        if ownership=='owned':
            run.check(guard);assert run.monitoring_failure is None
        else:
            with pytest.raises(RuntimeError):run.check(guard)
            failure=deepcopy(run.monitoring_failure)
            assert failure['stage']=='new_context_ownership'
            assert failure['expected_contexts']==[99] and failure['actual_contexts']==[88,99]
            assert failure['ownership_checks'][0]['pid']==88 and failure['ownership_checks'][0]['created']==2.
            assert ('owned' in failure['ownership_checks'][0])==(ownership=='foreign')
            assert 'traceback' in failure and failure['worker_pid'] is None
            with pytest.raises(RuntimeError):run.check(guard)
            assert run.monitoring_failure==failure
    run.retain(guard);run.release()
    retained=json.loads((run.destination/'guard.json').read_text())
    assert retained['monitoring_failure']==run.monitoring_failure


def test_slow_worker_scan_does_not_block_activity_lock(normal,monkeypatch):
    from threading import Event,Thread
    run=create(normal);entered=Event();release=Event();errors=[]
    def scan(*args,**kwargs):
        entered.set()
        if not release.wait(5):raise RuntimeError('test scan timeout')
    monkeypatch.setattr(r.runtime,'check_model_workers',scan)
    with LOCAL_LOCK,_GPU_LOCK,r.runtime.execution_lease():
        guard=g.Guard.for_student1_review(normal.tmp,normal.snapshot['backend'],run,monitor_job=None,additional_activity={99:2.})
        def check():
            try:run.check(guard)
            except Exception as exc:errors.append(exc)
        thread=Thread(target=check);thread.start()
        try:
            assert entered.wait(3)
            assert guard.lock.acquire(timeout=1), 'worker scan blocked GPU telemetry'
            guard.lock.release()
        finally:
            release.set();thread.join(5)
        assert not thread.is_alive() and not errors
    run.release()


def test_normal_readiness_reports_same_policy_without_upload_or_reservation(normal):
    snapshot=deepcopy(normal.snapshot);snapshot['resources']=[dict(available_ram_gib=9,gpu_free_mib=4096)];snapshot['frames']=[{}]*5
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(shared,'capture_snapshot',lambda:snapshot)
        result=r.readiness()
    assert result['ready'] and result['activity_policy']==r.PROFILE
    assert result['resources_reserved'] is False and result['attempt_consumed'] is False
    assert shared._ACTIVE is None and not (normal.root/'USE.json').exists()


def test_normal_diagnostics_retain_no_duplicate_private_photo_or_masks(normal):
    run=create(normal);folder=normal.tmp/'worker';folder.mkdir()
    (folder/'input.png').write_bytes(b'private photo');(folder/'0-mask.png').write_bytes(b'mask')
    (folder/'request.json').write_text('loading secret');(folder/'SYSTEM.jsonl').write_text('{}\n')
    class Guard:
        def diagnostics(self):return {'mock_cpu':True}
    guard=Guard();guard.folder=folder
    run.retain(guard);run.release()
    assert {p.name for p in run.destination.iterdir()}=={'SYSTEM.jsonl','guard.json'}


def test_published_capture_and_media_remain_private_unverified_with_expiry_hashes(normal):
    from hashlib import sha256
    run=create(normal);folder=normal.tmp/'handoff';folder.mkdir()
    (folder/'input.png').write_bytes(b'private full photo')
    (folder/'request.json').write_text('parent-only permit')
    (folder/'capture.json').write_text('{"unverified":true}')
    for name in ('0-mask_png.png','0-crop_png.png'):(folder/name).write_bytes(name.encode())
    class Guard:
        def diagnostics(self):return {'cpu_fixture':True}
    guard=Guard();guard.folder=folder;run.retain(guard)
    manifest=json.loads((run.destination/'unverified-media.json').read_text())['data']
    assert manifest['version']=='unverified-worker-media-1.0.0'
    assert {v['name'] for v in manifest['files']}=={'0-mask_png.png','0-crop_png.png'}
    assert all(sha256((run.destination/v['name']).read_bytes()).hexdigest()==v['sha256'] for v in manifest['files'])
    assert (run.destination/'unverified-capture.json').read_text()=='{"unverified":true}'
    assert not (run.destination/'input.png').exists() and not (run.destination/'request.json').exists()
    (folder/'execution-stage.jsonl').write_text('{"stage":"result_acknowledged"}\n')
    run.retain_final_stage(folder)
    assert 'result_acknowledged' in (run.destination/'execution-stage-final.jsonl').read_text()
    run.release()


def test_actual_asgi_request_context_reaches_thread_and_excludes_other_setup(rig,monkeypatch):
    import asyncio
    from types import SimpleNamespace
    monkeypatch.setenv(r.ENVIRONMENT,r.PROFILE)
    monkeypatch.setattr(r,'WindowsProbe',shared.WindowsProbe)
    app=FastAPI();app.middleware('http')(shared.request_barrier)
    @app.post('/api/v1/outfit-reviews/clothes/photos/cpu/extract')
    async def endpoint():
        def work():
            with LOCAL_LOCK,_GPU_LOCK,r.runtime.execution_lease():
                run=r.ReviewRun({'model_sha256':shared.WEIGHTS_SHA},rig.tmp/'no-images')
                try:
                    guard=g.Guard.for_student1_review(rig.tmp,rig.snapshot['backend'],run,monitor_job=None,additional_activity={99:2.})
                    assert shared._ACTIVE is run and shared._IN_FLIGHT==1
                    async def forbidden(_):pytest.fail('Competing model setup must not enter')
                    request=SimpleNamespace(method='POST',url=SimpleNamespace(path='/api/v1/processing/jobs'))
                    response=asyncio.run(shared.request_barrier(request,forbidden));assert response.status_code==409
                    return {'scoped':True,'model_execution':False}
                finally:run.release()
        return await run_in_threadpool(work)
    result=TestClient(app).post('/api/v1/outfit-reviews/clothes/photos/cpu/extract')
    assert result.status_code==200 and result.json()['scoped']
    assert shared._ACTIVE is None and shared._IN_FLIGHT==0
