"""Vision-only deployment regression. No model loading or GPU execution."""
from pathlib import Path

from app.application.outfit_review.runtime import (
    QwenObserver, QwenObserverV11, QwenObserverNormalized, QwenReasonedAssessor,
)


def command(runner, **kw):
    return runner._command(Path('cache'), Path('worker.exe'), 1234, **kw)


def test_new_vision_changes_only_layer_count_and_keeps_full_visual_inputs():
    old = command(QwenObserverV11())
    new = command(QwenObserverNormalized())
    expected = old.copy()
    expected[expected.index('--gpu-layers')+1] = '32'
    assert new == expected
    assert new[new.index('--image-min-tokens')+1] == '1024'
    assert new[new.index('--image-max-tokens')+1] == '1024'
    assert new[new.index('--ctx-size')+1] == '6144'
    assert '--no-mmproj-offload' in new
    assert new[new.index('--cache-ram')+1] == '0'
    assert new[new.index('--fit')+1] == 'off'


def test_feedback_and_historical_runners_keep_previous_allocation():
    for runner in (QwenObserver(), QwenObserverV11(), QwenReasonedAssessor()):
        old = command(runner)
        assert old[old.index('--gpu-layers')+1] == '16'
    text = command(QwenReasonedAssessor(), text_only=True)
    assert text[text.index('--gpu-layers')+1] == '16'
    assert '--mmproj' not in text
    assert command(QwenObserverNormalized(), text_only=True) == text


def test_resource_policy_is_unchanged():
    from app.application.outfit_review.guard import Policy, RAM_FLOOR, VRAM_FLOOR
    assert RAM_FLOOR == 2*2**30 and VRAM_FLOOR == 512
    assert Policy.resources(RAM_FLOOR, VRAM_FLOOR) is None
    assert Policy.resources(RAM_FLOOR-1, VRAM_FLOOR)
    assert Policy.resources(RAM_FLOOR, VRAM_FLOOR-1)
