from types import SimpleNamespace as Obj
from copy import deepcopy
import pytest
from app.application.outfit_review.device_provenance import describe
from app.development.outfit_review_pilot.student1_worker import source_hashes


def test_checkpoint_does_not_masquerade_as_predictor_device():
    model=Obj(device='cpu',predictor=Obj(device='cuda:0',model=Obj(device='cuda:0'),args=Obj(device=None)))
    before=deepcopy(model)
    value=describe(model)
    assert value['checkpoint']['value']=='cpu'
    assert value['predictor']['value']==value['backend']['value']=='cuda:0'
    assert value['requested']['state']=='unavailable' and not value['device_selection_changed']
    assert model==before


@pytest.mark.parametrize('requested', ['cpu','cuda:0',0])
def test_effective_request_is_recorded_without_selection(requested):
    value=describe(Obj(predictor=Obj(args=Obj(device=requested))))
    assert value['requested']['value']==str(requested)
    assert value['checkpoint']['state']==value['backend']['state']=='unavailable'


def test_missing_predictor_is_unavailable_not_assumed_cpu():
    value=describe(Obj(device='cpu'))
    assert value['predictor']['value'] is None and value['backend']['value'] is None
    assert 'app/application/outfit_review/device_provenance.py' in source_hashes()


def test_real_installed_ultralytics_is_inspected_as_text_only():
    from pathlib import Path
    import sys
    root=Path(sys.executable).parents[1]/'Lib/site-packages/ultralytics'
    # The venv may delegate sys.executable to base Python on Windows.
    if not root.is_dir():root=Path(__file__).parents[1]/'.venv/Lib/site-packages/ultralytics'
    text=(root/'engine/predictor.py').read_text(encoding='utf-8')
    assert 'self.device = self.model.device' in text
    assert 'AutoBackend(' in text
