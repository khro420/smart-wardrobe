"""Request-local policy resolution preserves independent verifier boundaries."""
from types import SimpleNamespace
from copy import deepcopy
import json
from pathlib import Path

import pytest

from app.application.recommendation.quality_context import QualityContextEvaluator


def test_quality_objective_is_reused_only_within_its_evaluator(monkeypatch):
    from app.application.recommendation.quality_context import ContextRelevancePolicy
    calls=[]
    class Policy:
        def resolve(self,request):
            calls.append(request)
            return SimpleNamespace(objective=request.context.bundle_id)
    monkeypatch.setattr(ContextRelevancePolicy,'load',lambda **_:Policy())
    # Construct just the private cache to avoid unrelated resource fixtures.
    def evaluator():
        value=object.__new__(QualityContextEvaluator)
        value._quality_objective_request=None
        value._quality_objective=None
        return value
    first=evaluator();independent=evaluator()
    a=SimpleNamespace(context=SimpleNamespace(bundle_id='context_a'))
    b=SimpleNamespace(context=SimpleNamespace(bundle_id='context_b'))
    assert first._objective_for(a)=='context_a'
    assert first._objective_for(a)=='context_a'
    assert independent._objective_for(a)=='context_a'
    assert first._objective_for(b)=='context_b'
    assert calls==[a,a,b]


def test_failed_resolution_is_not_cached(monkeypatch):
    from app.application.recommendation.quality_context import ContextRelevancePolicy
    calls=[]
    class Policy:
        def resolve(self,request):
            calls.append(request)
            raise ValueError('unregistered policy')
    monkeypatch.setattr(ContextRelevancePolicy,'load',lambda **_:Policy())
    value=object.__new__(QualityContextEvaluator)
    value._quality_objective_request=None
    value._quality_objective=None
    request=SimpleNamespace(context=SimpleNamespace(bundle_id='context_a'))
    for _ in range(2):
        with pytest.raises(ValueError,match='unregistered policy'):
            value._objective_for(request)
    assert len(calls)==2


def test_previous_quality_resource_is_accepted_without_accepting_tampering():
    from app.application.recommendation.registered_archive_resources import accepts_resources
    path=Path(__file__).parents[1]/'app/application/recommendation/config/registered_pre_context_performance_resources.v1.json'
    version='registered-wardrobe-quality-1.6.2'
    old=json.loads(path.read_text(encoding='utf-8'))['resources'][version]
    assert accepts_resources(old,{},version)
    altered=deepcopy(old)
    altered['quality_implementation_sha256']='0'*64
    assert not accepts_resources(altered,{},version)


def test_checkpoint_dispatch_is_exact_and_does_not_skip_selected_reader(monkeypatch):
    from app.application.recommendation import registered_recommendations as dispatch
    from app.application.recommendation.registered_archive_resources import checkpoint_reader_version
    path=Path(__file__).parents[1]/'app/application/recommendation/config/registered_pre_consolidated_resources.v1.json'
    for version,resources in json.loads(path.read_text())['resources'].items():
        assert checkpoint_reader_version(resources)==version
        changed=deepcopy(resources);changed['grammar_sha256']='0'*64
        assert checkpoint_reader_version(changed) is None
    version='registered-wardrobe-quality-1.6.2';resources=json.loads(path.read_text())['resources'][version]
    calls=[]
    def reader(v):
        calls.append(v)
        return SimpleNamespace(restore_rows=lambda catalog,gender:('verified-by-selected-reader',catalog,gender))
    monkeypatch.setattr(dispatch,'_reader',reader)
    catalog=dict(resources=resources)
    assert dispatch.restore_rows(catalog,'female')==('verified-by-selected-reader',catalog,'female')
    assert calls==[version]
