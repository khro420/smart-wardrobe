"""Retained actual dependency evidence and disposable authenticated software checks."""
import pytest
from app.application.recommendation import registered_recommendations as dispatch
from app.application.outfit_review import review_request_v15 as review
from tests.test_shared_occasion_policy import install, sports_control
from tests.test_shared_occasion_policy import BANK
from tests.test_recommender_quality import (mixed,bank,composition_boundary,category_api,language_api,
    palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,
    release,lifecycle,post)


@pytest.mark.parametrize('raw',['I want to look sporty.','I want to look sportty.'])
def test_reviewer_typed_request_uses_retained_dependency_evidence(monkeypatch,raw):
    install(monkeypatch)
    from app.application.nlp import cpu_resource_guard
    monkeypatch.setattr(cpu_resource_guard,'guarded_cpu',lambda fn,*a:fn(*a))
    value=review.interpret(raw,'','')
    assert value['fully_interpreted'],value['unresolved']
    assert value['sources']['goal']==raw
    assert value['review_objectives'][0]['value']=='sporty'
    assert review.validate(value,dict(goal=raw,occasion='',requirements=''))==value


def test_new_registered_profile_signed_selection_history_and_old_approval_isolation(mixed,monkeypatch):
    client,_,wearer,ids,_,_=mixed;install(monkeypatch)
    sports_control(client,ids)
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'consolidated_v1')
    monkeypatch.setattr(dispatch.active(),'_guarded_cpu',lambda fn,*a:fn(*a))
    response=post(client,wearer,'I want to look sporty.')
    assert response.status_code==201,response.text
    record=response.json()
    assert record['provenance']['registered_wardrobe_selection']['version']=='registered-wardrobe-quality-1.7.0'
    history=client.get('/api/v1/chats/'+record['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer})
    assert history.status_code==200,history.text
    assert history.json()['recommendation']['provenance']==record['provenance']
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'shopping_purpose_v1')
    assert client.get('/api/v1/chats/'+record['chat_id'],headers={'X-Wardrobe-Profile-Id':wearer}).status_code==200


def test_authenticated_new_review_route_and_original_typo_binding(lifecycle,monkeypatch,tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api import outfit_review_active_routes as routes
    from app.application.outfit_review import review_dispatch
    from app.infrastructure.security import issue_access_token
    from app.application.nlp import cpu_resource_guard
    from tests.test_shared_occasion_end_to_end import configure_review,image,review_body
    install(monkeypatch)
    monkeypatch.setattr(cpu_resource_guard,'guarded_cpu',lambda fn,*a:fn(*a))
    configure_review(monkeypatch,tmp_path)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CONSOLIDATED)
    app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
    client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
    base='/api/v1/outfit-reviews/clothes'
    assert client.get(base+'/capabilities').status_code==401
    client.headers['Authorization']='Bearer '+issue_access_token('disposable-consolidated-review')
    assert client.get(base+'/capabilities').json()['request_feedback_version']=='active-review-request-feedback-1.7.0'
    photo=client.post(base+'/photos',files={'file':('authored-control.png',image(),'image/png')},data={'permission':'true'})
    assert photo.status_code==201,photo.text
    raw='I want to look sportty.';body=review_body(raw,'casual')
    body['review_request_version']=review_dispatch.CONSOLIDATED
    response=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body)
    assert response.status_code==200,response.text
    result=response.json()['occasion_feedback']
    assert result['version']=='active-review-request-feedback-1.7.0'
    assert result['review_assessment']['request']['sources']['goal']==raw
    assert result['review_assessment']['objective_outcomes'][0]['state']=='tension'
    assert 'not achieved' in result['presentation']['summary']
    assert result['review_assessment']['appearance_evaluation']['scores'] is None
    import os,json
    from pathlib import Path
    if os.getenv('SMART_WARDROBE_CONSOLIDATED_API_EVIDENCE'):
        Path(os.environ['SMART_WARDROBE_CONSOLIDATED_API_EVIDENCE']).write_text(json.dumps(response.json(),indent=2),encoding='utf8')


@pytest.mark.parametrize('case',[c for c in BANK['paired_cases'] if c['id'].startswith('P')],ids=lambda c:c['id'])
def test_new_consumers_preserve_retained_22_contexts_and_roles(monkeypatch,case):
    install(monkeypatch)
    from app.application.nlp import cpu_resource_guard
    from app.development.mixed_wardrobe import semantic_category_consolidated as language
    from app.development.mixed_wardrobe import semantic_consolidated,semantic_shared
    monkeypatch.setattr(semantic_consolidated,'score',semantic_shared.score)
    monkeypatch.setattr(cpu_resource_guard,'guarded_cpu',lambda fn,*a:fn(*a))
    proposal=language.propose(case['assistant']);document=language.document(case['assistant'],proposal)
    assert proposal['slots']['context']==case['expected_context']
    result=review.interpret(case['review'],'','')
    assert not result['unresolved'],result['unresolved']
    assert {e['interpretation']['context'] for e in result['occasions']}=={case['expected_context']}
    assert document['grammar_version']=='hybrid-semantic-intent-1.9.0'


def test_current_authenticated_homepage_uses_explicit_wearer_and_no_nlp(mixed,monkeypatch):
    client,_,wearer,ids,_,_=mixed
    monkeypatch.setenv('SMART_WARDROBE_HOMEPAGE_ENABLED','true')
    from app.infrastructure.workflow_runtime import configure_local_workflow
    configure_local_workflow()
    from app.development.mixed_wardrobe import semantic_model
    monkeypatch.setattr(semantic_model,'load',lambda:(_ for _ in ()).throw(AssertionError('Homepage must not load NLP')))
    keys=[]
    for n in range(3):
        response=client.post('/api/v1/recommendations/homepage',json=dict(submission_key='consolidated-home-'+str(n),wearer_profile_id=wearer),headers={'X-Wardrobe-Profile-Id':wearer})
        assert response.status_code==201,response.text
        result=response.json()['recommendation']
        assert result['chat_id'] is None and result['score_metadata'] is None
        keys.append(tuple((r['garment_role'],r['garment_id']) for r in result['items']))
    assert all(a!=b for a,b in zip(keys,keys[1:]))
    replay=client.post('/api/v1/recommendations/homepage',json=dict(submission_key='consolidated-home-2',wearer_profile_id=wearer),headers={'X-Wardrobe-Profile-Id':wearer})
    assert replay.status_code==200 and replay.json()['replayed']


def test_new_profile_exact_rating_and_alternative_keep_mandatory_conditions(mixed,monkeypatch):
    client,_,wearer,ids,_,_=mixed;install(monkeypatch)
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'consolidated_v1')
    monkeypatch.setattr(dispatch.active(),'_guarded_cpu',lambda fn,*args:fn(*args))
    response=post(client,wearer,'I need black trousers.')
    assert response.status_code==201,response.text
    record=response.json();headers={'X-Wardrobe-Profile-Id':wearer}
    path='/api/v1/recommendations/'+record['id']+'/feedback'
    neutral=client.get(path,params={'wearer_profile_id':wearer},headers=headers)
    assert neutral.status_code==200 and neutral.json()['verdict'] is None
    for verdict in ('like','dislike','clear'):
        expected=None if verdict=='clear' else verdict
        saved=client.put(path,json={'wearer_profile_id':wearer,'verdict':verdict},headers=headers)
        assert saved.status_code==200,saved.text
        assert saved.json()['verdict']==expected and saved.json()['recommendation_id']==record['id']
        assert client.get(path,params={'wearer_profile_id':wearer},headers=headers).json()['verdict']==expected
    action=record['registered_continuation']['next_action'];assert action
    child=post(client,wearer,'I need black trousers.',action['submission_key'],refinement=action['refinement'])
    assert child.status_code==201,child.text
    alternate=child.json();assert alternate['id']!=record['id']
    before=record['provenance']['registered_wardrobe_selection']['decision']
    after=alternate['provenance']['registered_wardrobe_selection']['decision']
    assert before['selected']['key']!=after['selected']['key']
    assert before['intent']['hard_intent']==after['intent']['hard_intent']
    assert alternate['score_metadata']['weights']==[
        {'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
