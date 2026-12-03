"""Capability-only descriptions; no policy mutation, inference or live data."""
import pytest
from dataclasses import asdict
from tests.test_attribute_cleanup import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle)
from app.application.recommendation.context_policy_registry import ContextPolicyRegistry
from app.application.recommendation import registered_recommendations as dispatch


@pytest.mark.parametrize('bundle,count,role_required',[('legacy_8_v1',8,True),('context_18_v1',18,True),('context_22_v1',22,True),('context_22_v2',22,False)])
def test_registry_describes_its_actual_bindings_without_altering_them(bundle,count,role_required):
    registry=ContextPolicyRegistry.load(bundle_id=bundle);before=asdict(registry);value=registry.capabilities()
    assert asdict(registry)==before
    assert value['context_count']==count
    assert sum(s['policy_available'] for s in value['situations'])==count
    assert 'provisional saved-style evidence' in value['limits']
    assert 'not universal occasion-admission prerequisites' in value['observations_description']
    assert 'Applicable explicit denials take priority' in value['limits']
    assert 'still require their reviewed evidence' not in value['limits']
    for s in value['situations']:
        b=registry.binding_for(s['id'])
        if b:
            assert s['supported_roles']==list(b.roles) and s['required_context']==list(b.required_context)
            assert s['evidence_contract']==b.evidence_contract and s['assumed_role']==b.assumed_role
    byid={s['id']:s for s in value['situations']}
    for sid in ('academic.presentation','professional.job_interview'):
        assert byid[sid]['role_required'] is role_required
    assert byid['ceremony.wedding']['assumed_role']=='guest'
    assert 'activity_preferences_description' not in value  # Requires an actually selected consumer.


@pytest.mark.parametrize('selected,bundle,count,activity',[
    ('stable_source_v1','context_18_v1',18,False),
    ('active_minilm_v1','context_18_v1',18,False),
    ('active_minilm_v2','context_18_v1',18,False),
    ('occasion_expansion_v1','context_22_v1',22,False),
    ('shared_occasion_v1','context_22_v2',22,False),
    ('manual_corrections_v1','context_22_v2',22,False),
    ('activity_category_v1','context_22_v2',22,True),
    ('attribute_cleanup_v1','context_22_v2',22,True)])
def test_authenticated_capability_route_reports_selected_consumer_without_inference(mixed,monkeypatch,selected,bundle,count,activity):
    client,_,_,_,_,_=mixed
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,selected)
    from app.development.mixed_wardrobe import semantic_model
    monkeypatch.setattr(semantic_model,'load',lambda:pytest.fail('Capability read attempted model loading'))
    module=dispatch.active();store=module.RegisteredStore()
    with store.connection() as c:
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        before={t:[tuple(r) for r in c.execute('SELECT * FROM "'+t+'"')] for t in tables}
    r=client.get('/api/v1/recommendations/capabilities');assert r.status_code==200,r.text
    value=r.json();support=value['context_support'];registered=value['registered_wardrobe']
    assert registered['context_count']==support['context_count']==count
    assert support['bundle_id']==value['context_ranking']['bundle_id']==bundle
    assert 'including supported multiple labels' in support['style_evidence_description']
    assert 'not a user-stated or verified dress code' in support['interview_default_description']
    assert ('activity_preferences_description' in support) is activity
    if activity:
        assert 'volleyball, badminton and running/jogging' in support['activity_preferences_description']
        assert 'Explicit category or sleeve requirements' in support['activity_preferences_description']
        assert registered['occasion_category_preferences']['mandatory'] is False
    if selected=='attribute_cleanup_v1':
        assert registered['grammar_version']=='hybrid-semantic-intent-1.8.0'
        assert registered['selection_version']=='registered-wardrobe-quality-1.6.1'
        assert support['context_count']==22
    with store.connection() as c:
        assert {t:[tuple(r) for r in c.execute('SELECT * FROM "'+t+'"')] for t in tables}==before


@pytest.mark.parametrize('bundle,count',[('legacy_8_v1',8),('context_18_v1',18)])
def test_unregistered_general_context_keeps_its_own_role_requirements(mixed,monkeypatch,bundle,count):
    client,_,_,_,_,_=mixed
    monkeypatch.setenv(dispatch.ENV,'disabled')
    # Isolate the old capability consumer from the fixture's unrelated P2/context18 dependency bundle.
    from types import SimpleNamespace
    from app.main import app
    from app.application.ports.assistant_runtime import assistant_service
    from app.application.nlp.general_context_interpreter import GeneralContextInterpreter
    legacy=SimpleNamespace(interpreter=GeneralContextInterpreter(bundle))
    monkeypatch.setitem(app.dependency_overrides,assistant_service,lambda:legacy)
    from app.development.mixed_wardrobe import semantic_model
    monkeypatch.setattr(semantic_model,'load',lambda:pytest.fail('Capability read attempted inference'))
    r=client.get('/api/v1/recommendations/capabilities');assert r.status_code==200,r.text
    value=r.json();assert not value['registered_wardrobe']['enabled']
    support=value['context_support']
    assert support['context_count']==count
    for s in support['situations']:
        if s['id'] in ('academic.presentation','professional.job_interview'):assert s['role_required']
    assert 'interview_default_description' not in support
    assert 'activity_preferences_description' not in support
