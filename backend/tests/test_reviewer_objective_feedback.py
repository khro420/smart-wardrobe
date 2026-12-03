"""Frozen assessment cases using authored confirmed garments."""
import json
import os
from pathlib import Path

import pytest
from tests.test_shared_occasion_end_to_end import configure_review, image, review_body

CASES = [
    ('Is this outfit suitable for going shopping?', None, False),
    ('I want to look vintage.', 'appearance', True),
    ('Do my colours match?', 'palette_goal', False),
    ('I want my colours to contrast.', 'palette_goal', True),
    ('Do my clothes match in style?', 'style_goal', False),
    ('I want contrasting styles.', 'style_goal', True),
    ('The dress code is formal.', 'dress_code', True),
    ("I'm going shopping and I want my colours to contrast.", 'palette_goal', True),
    ('I want to look casual.', 'appearance', False),
    ('I want my colours to contrast.', 'unknown', False),
    ('I want to look vintage. I want to look sporty.', 'conflict', False),
    ("I'm attending a job interview and I must wear black trousers.", 'mandatory', True),
    ("I'm attending a job interview and I must wear white trousers.", 'mandatory_failure', False),
    ('I want contrasting styles. I must wear casual clothing.', 'protected_style', False),
]


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_OBJECTIVE_CPU') != 'true', reason='Guarded real CPU NLP and disposable authenticated API')
@pytest.mark.parametrize('question,axis,mismatch', CASES)
def test_objective_assessment(monkeypatch, tmp_path, question, axis, mismatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api import outfit_review_active_routes as routes
    from app.application.outfit_review import review_dispatch
    from app.infrastructure.persistence.postgresql_repository import initialise_database
    from app.infrastructure.security import issue_access_token

    initialise_database()
    app = FastAPI()
    app.include_router(routes.router, prefix='/api/v1')
    client = TestClient(app, base_url='http://localhost', client=('127.0.0.1', 50000))
    root = '/api/v1/outfit-reviews/clothes'
    assert client.get(root+'/capabilities').status_code == 401
    client.headers['Authorization'] = 'Bearer '+issue_access_token('disposable-objective-assessment')
    configure_review(monkeypatch, tmp_path)
    monkeypatch.setenv(review_dispatch.OVERRIDE, review_dispatch.INTENT)
    monkeypatch.setenv('SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK', '1.6.1')
    assert client.get(root+'/capabilities').json()['request_feedback_version'] == 'active-review-request-feedback-1.6.1'
    photo = client.post(root+'/photos', files={'file':('control.png', image(), 'image/png')}, data={'permission':'true'})
    body = review_body(question, 'casual')
    body['review_request_version'] = review_dispatch.INTENT
    for g in body['garments']:
        g['colours'] = dict(state='observed', values=['black'])
    if axis == 'unknown':
        body['garments'][0]['colours'] = dict(state='unknown', values=[])
    response = client.post(root+'/photos/'+photo.json()['id']+'/evaluate', json=body)
    assert response.status_code == 200, response.text
    result = response.json()['occasion_feedback']
    if os.getenv('SMART_WARDROBE_OBJECTIVE_EVIDENCE'):
        import hashlib
        directory = Path(os.environ['SMART_WARDROBE_OBJECTIVE_EVIDENCE'])
        directory.mkdir(parents=True, exist_ok=True)
        (directory/(hashlib.sha256((question+str(axis)).encode()).hexdigest()+'.json')).write_text(
            json.dumps(dict(input=body, result=result), indent=2), encoding='utf-8')
    a = result['review_assessment']
    advice = a['appearance_evaluation']['advice']
    outcomes = a['objective_outcomes']
    if mismatch and axis not in ('mandatory',):
        assert any(r['objective'] == axis and r['state'] == 'tension' for r in outcomes)
        assert 'not achieved' in result['presentation']['summary']
        assert advice
        assert 'hypothetical' in result['presentation']['improvement']
    if axis == 'unknown':
        assert next(r for r in outcomes if r['objective']=='palette_goal')['state'] == 'unresolved'
        assert not advice
    if axis in ('conflict', 'mandatory_failure', 'protected_style'):
        assert not advice
    if axis == 'mandatory_failure':
        assert any(r['truth'] is False for r in a['requirements'])
        assert 'mandatory' in result['presentation']['summary'].lower()
    if axis == 'mandatory':
        assert all(r['truth'] is True for r in a['requirements'])
        assert advice
        assert any('black trousers' in r['text'] and r['target']=='smart_casual' for r in advice)
    if question.startswith("I'm going shopping"):
        assert any(r['objective']=='occasion' and r['state']=='alignment' for r in outcomes)
        assert 'Other assessed goals match' in result['presentation']['summary']


def test_historical_assessment_selector(monkeypatch):
    from app.application.outfit_review import review_dispatch, review_feedback_v16, review_feedback_v161
    monkeypatch.setenv(review_dispatch.OVERRIDE, review_dispatch.INTENT)
    monkeypatch.delenv('SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK', raising=False)
    assert review_dispatch.resolve(review_dispatch.INTENT)[0] == review_feedback_v16.build
    monkeypatch.setenv('SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK', '1.6.1')
    assert review_dispatch.resolve(review_dispatch.INTENT)[0] == review_feedback_v161.build

@pytest.mark.parametrize('axis,values,state', [
    ('palette_goal', ['black', 'white'], 'alignment'),
    ('palette_goal', ['black', 'black'], 'tension'),
    ('style_goal', ['casual', 'sporty'], 'alignment'),
    ('style_goal', ['casual', 'casual'], 'tension'),
])
def test_confirmed_contrast_outcomes(axis, values, state):
    from app.application.outfit_review.review_feedback_v161 import outcomes
    field = 'colours' if axis=='palette_goal' else 'style'
    inventory = [dict(id=str(n), role=role, **{field:dict(state='observed',values=[v])})
                 for n,(role,v) in enumerate(zip(('upper','lower'),values),1)]
    refs = {}
    for n,g in enumerate(inventory,1):
        for f in (field, 'role'):
            refs[f'item{n}.{f}'] = dict(state='confirmed', value=g[f]['values'] if f==field else [g[f]],garment_ids=[g['id']])
    r = dict(assessment=dict(inventory=inventory),review_assessment=dict(
        evidence_references=refs, request=dict(review_objectives=[dict(axis=axis,value='intentional_contrast',status='understood',source={})]),
        appearance_evaluation=dict(dimensions=[])))
    assert outcomes(r)[0]['state']==state


@pytest.mark.parametrize('attribute', ['palette_colour', 'style'])
def test_mandatory_changed_attribute_withheld(attribute):
    from app.application.outfit_review.review_feedback_v161 import options
    field = 'colours' if attribute=='palette_colour' else 'style'
    axis = 'palette_goal' if field=='colours' else 'style_goal'
    g = dict(id='g',category='shirt',role='upper',colours=dict(state='observed',values=['black']),style=dict(state='observed',values=['casual']))
    refs = {f'item1.{f}':dict(state='confirmed',value=g[f]['values'] if isinstance(g[f],dict) else [g[f]],garment_ids=['g']) for f in ('category',field,'colours')}
    r = dict(assessment=dict(inventory=[g]),review_assessment=dict(request=dict(unresolved=[],review_objectives=[]),
             requirements=[dict(optional=False,truth=True,applicable_items=['item1'],predicates=[dict(attribute=attribute)],identity_sha256='requirement')],
             evidence_references=refs,appearance_evaluation=dict(restriction_bindings=[])))
    assert options(r,[dict(state='tension',objective=axis,target='intentional_contrast')])==[]
