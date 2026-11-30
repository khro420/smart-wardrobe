"""Fake-clock session regressions; no GPU, live storage or model inference."""
from pathlib import Path
from threading import Event

import pytest

from app.application.outfit_review.service import ReviewError, ReviewService
from app.application.outfit_review.runtime import QwenObserver, QwenReasonedAssessor
from tests.test_outfit_review_prototype import observer, occasion, analyzed


@pytest.fixture
def clocked():
    now = [0.]
    service = ReviewService(observer, occasion, clock=lambda: now[0], cleanup=False)
    try:
        yield service, now
    finally:
        service.close()


def confirmed(service):
    view = analyzed(service)
    return service.confirm(view['id'], 'alice', view['revision'], True)


def test_read_polling_and_photo_do_not_renew_private_data(clocked):
    service, now = clocked
    view = confirmed(service)
    now[0] = 899
    assert service.view(view['id'], 'alice')['expires_in_seconds'] == 1
    assert service.photo(view['id'], 'alice')
    now[0] = 901
    with pytest.raises(ReviewError, match='expired'):
        service.view(view['id'], 'alice')


@pytest.mark.parametrize('failure', ['preload', 'occasion', 'unexpected'])
def test_failure_retains_confirmation_and_renews_shared_lease(clocked, failure):
    service, now = clocked
    view = confirmed(service)
    original = service.entries[view['id']].confirmation
    now[0] = 890

    def fail(*args):
        now[0] = 930  # Beyond the original photo deadline.
        if failure == 'preload':
            raise ReviewError('PreloadRamUnavailable', '8 GiB required', 503)
        raise ValueError('Unsupported occasion') if failure == 'occasion' else RuntimeError('Worker stopped')

    service.judge = fail
    if failure == 'occasion':
        service.occasion = fail
    service.evaluate(view['id'], 'alice', view['revision'], 'Library', True, True).result(3)
    after = service.view(view['id'], 'alice')
    assert after['confirmed'] and after['state'] == 'failed' and after['result'] is None
    assert service.entries[view['id']].confirmation is original
    assert after['expires_in_seconds'] == 900
    assert 'No review was confirmed' not in after['error']['message']
    assert service.photo(view['id'], 'alice')
    # A supported CPU request can reuse the actual server confirmation.
    service.occasion = occasion
    service.evaluate(view['id'], 'alice', view['revision'], 'Library').result(3)
    assert service.view(view['id'], 'alice')['state'] == 'completed'


def test_accepted_work_crosses_upload_deadline_and_completion_renews(clocked):
    service, now = clocked
    view = confirmed(service)
    started, finish = Event(), Event()

    def judge(*args):
        started.set()
        assert finish.wait(3)
        return {'fixture': 'not a model assessment'}

    service.judge = judge
    now[0] = 899
    future = service.evaluate(view['id'], 'alice', view['revision'], 'Library', True, True)
    assert started.wait(2)
    now[0] = 1000
    service.prune()
    assert service.view(view['id'], 'alice')['state'] == 'reviewing'
    finish.set()
    future.result(3)
    assert service.view(view['id'], 'alice')['expires_in_seconds'] == 900


def test_foreign_or_invalid_action_cannot_renew_and_expired_failure_cannot_revive(clocked):
    service, now = clocked
    view = confirmed(service)
    expiry = service.entries[view['id']].expires
    now[0] = 850
    with pytest.raises(ReviewError):
        service.evaluate(view['id'], 'bob', view['revision'], 'Library')
    with pytest.raises(ReviewError):
        service.evaluate(view['id'], 'alice', 'wrong', 'Library')
    assert service.entries[view['id']].expires == expiry
    now[0] = 901
    service._failure(view['id'], 'alice', ReviewError('Late', 'Late failure'))
    assert view['id'] not in service.entries


def test_text_feedback_omits_projector_without_reducing_context_or_visual_detail():
    runner = QwenObserver()
    visual = runner._command(Path('cache'), Path('worker.exe'), 1234)
    text = runner._command(Path('cache'), Path('worker.exe'), 1234, text_only=True)
    assert '--mmproj' in visual and '--no-mmproj-offload' in visual
    assert '--mmproj' not in text and '--no-mmproj-offload' not in text
    assert visual[visual.index('--image-max-tokens')+1] == '1024'
    for command in (visual, text):
        assert command[command.index('--ctx-size')+1] == '6144'
        assert command[command.index('--gpu-layers')+1] == '16'
        assert command[command.index('--cache-ram')+1] == '0'


def test_reasoned_feedback_declares_text_only_using_unchanged_grounding(monkeypatch):
    from app.application.outfit_review import assessment_v12
    runner = QwenReasonedAssessor()
    monkeypatch.setattr(assessment_v12, 'request_payload', lambda *a: {'confirmed': True})
    monkeypatch.setattr(assessment_v12, 'decoding_schema', lambda *a: {'type': 'object'})
    monkeypatch.setattr(runner, 'guarded', lambda execute: execute(Path('cache'), Path('worker.exe')))
    monkeypatch.setattr(QwenObserver, '_run', lambda self, image, png, folder, executable, task: (png, task))
    from types import SimpleNamespace
    confirmation = SimpleNamespace(review=SimpleNamespace(original=SimpleNamespace(image=None)))
    png, task = runner.generate(confirmation, None)
    assert png == b'' and task['text_only'] is True
    assert all(isinstance(m['content'], str) for m in task['messages'])
    assert task['parse'] and task['error_code'] == 'InvalidAssessment'


@pytest.mark.parametrize('failure', ['preload', 'http', 'safety'])
def test_runtime_failure_diagnostics_are_specific_and_worker_is_cleaned(monkeypatch, tmp_path, failure):
    from app.application.outfit_review import runtime, guard, windows_job
    from contextlib import nullcontext
    from threading import RLock
    from types import SimpleNamespace
    from io import BytesIO
    from urllib.error import HTTPError
    import psutil

    class FakeGuard:
        def __init__(self, *a, **kw):
            self.lock, self.unsafe = RLock(), None
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def attach(self, proc): pass
        def safe(self): pass
        def preflight(self):
            if failure == 'preload': raise RuntimeError('Preload refused')
            return {'fixture': True}

    instance = FakeGuard()
    class Proc:
        pid = 1234
        ended = False
        def poll(self): return 0 if self.ended else None
        def terminate(self): self.ended = True
        def wait(self, timeout): return 0
    proc = Proc()
    monkeypatch.setattr(guard, 'Guard', lambda *a, **kw: instance)
    monkeypatch.setattr(guard, 'discover_backend', lambda: {})
    monkeypatch.setattr(windows_job, 'OwnedJob', lambda: nullcontext(SimpleNamespace(attach=lambda pid: None)))
    monkeypatch.setattr(runtime.subprocess, 'Popen', lambda *a, **kw: proc)
    monkeypatch.setattr(psutil, 'Process', lambda pid: SimpleNamespace(children=lambda recursive: []))
    monkeypatch.setattr(psutil, 'net_connections', lambda kind: [])
    monkeypatch.setattr(psutil, 'virtual_memory', lambda: SimpleNamespace(available=6*2**30))
    def urlopen(request, **kw):
        if request.full_url.endswith('/health'): return BytesIO(b'{"status":"ok"}')
        if failure == 'safety':
            instance.unsafe = {'reason': 'GPU activity measurement invalid or missing'}
            raise RuntimeError('Safety stop')
        raise HTTPError(request.full_url, 400, 'Bad Request', None, None)
    monkeypatch.setattr(runtime.urllib.request, 'urlopen', urlopen)
    runner = QwenObserver()
    with pytest.raises(ReviewError) as caught:
        runner._run(None, b'', tmp_path, tmp_path/'worker.exe')
    assert runner.last_metrics['wall_seconds'] >= 0
    if failure == 'preload':
        assert caught.value.code == 'PreloadRamUnavailable'
        assert '6.00 GiB' in caught.value.message
        assert runner.last_metrics['stage'] == 'preflight'
    else:
        assert proc.ended
        assert runner.last_metrics['stage'] == 'inference'
        if failure == 'http':
            assert runner.last_metrics['http_status'] == 400
            assert runner.last_metrics['exception_type'] == 'HTTPError'
        else:
            assert caught.value.code == 'ResourceSafetyStop'
            assert runner.last_metrics['safety_stop'] == instance.unsafe['reason']
