"""Exact final manual examples through authenticated disposable assessment APIs."""
import json
import os
from pathlib import Path
import pytest
from tests.test_shared_occasion_end_to_end import configure_review, image, review_body

QUESTIONS = [
    'Is this outfit suitable for a job interview?',
    'I want to look smart casual.',
    'I want my colours to contrast.',
    'I want contrasting styles.',
    "I'm playing volleyball.",
    'I must wear black trousers.',
    "I'm attending a presentation and I must wear a white shirt.",
]


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_REVIEWER_FINAL_CPU') != 'true', reason='Guarded genuine CPU NLP')
@pytest.mark.parametrize('question', QUESTIONS)
def test_exact_manual_cases(monkeypatch,tmp_path,question):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api import outfit_review_active_routes as routes
    from app.application.outfit_review import review_dispatch
    from app.infrastructure.persistence.postgresql_repository import initialise_database
    from app.infrastructure.security import issue_access_token

    initialise_database()
    app=FastAPI()
    app.include_router(routes.router,prefix='/api/v1')
    client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
    client.headers['Authorization']='Bearer '+issue_access_token('disposable-final-reviewer')
    configure_review(monkeypatch,tmp_path)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.INTENT)
    monkeypatch.setenv('SMART_WARDROBE_REVIEWER_OBJECTIVE_FEEDBACK','1.6.2')
    root='/api/v1/outfit-reviews/clothes'
    photo=client.post(root+'/photos',files={'file':('control.png',image(),'image/png')},data={'permission':'true'})
    body=review_body(question,'smart casual')
    body['review_request_version']=review_dispatch.INTENT
    body['garments'][0].update(category='top',colours=dict(state='observed',values=['white']))
    body['garments'][1].update(category='trousers',colours=dict(state='observed',values=['beige']))
    response=client.post(root+'/photos/'+photo.json()['id']+'/evaluate',json=body)
    assert response.status_code==200,response.text
    value=response.json()['occasion_feedback']
    assert value['version']=='active-review-request-feedback-1.6.2'
    assessment=value['review_assessment']
    presentation=value['presentation']
    if question=='I want to look smart casual.':
        assert 'matches the assessed goals' in presentation['summary']
        assert not assessment['request']['unresolved']
    if question=='I want contrasting styles.':
        assert 'not achieved' in presentation['summary']
        assert 'Keep your required details.' not in presentation['improvement'] or presentation['improvement'].count('Keep your required details.')==1
    if question=='I must wear black trousers.':
        assert any(r['truth'] is False for r in assessment['requirements'])
    if 'white shirt' in question:
        assert any(r['truth'] is None for r in assessment['requirements'])
        assert 'specific clothing type' in presentation['explanation']
        assert 'white colour' in presentation['explanation']
        assert 'colour of the shirt is not verified' not in presentation['explanation']
    if 'volleyball' in question:
        assert assessment['request']['occasions'][0]['interpretation']['context']=='activity.sports_exercise'
        assert any(d['objective']=='occasion' and d['state']=='tension' for d in assessment['objective_outcomes'])
        # Existing category defaults apply to confirmed sporty garments only.
        assert not any(d['dimension']=='category_preference' for d in assessment['appearance_evaluation']['dimensions'])
    if os.getenv('SMART_WARDROBE_REVIEWER_FINAL_EVIDENCE'):
        import hashlib
        p=Path(os.environ['SMART_WARDROBE_REVIEWER_FINAL_EVIDENCE']);p.mkdir(parents=True,exist_ok=True)
        (p/(hashlib.sha256(question.encode()).hexdigest()+'.json')).write_text(json.dumps(dict(input=body,result=value),indent=2),encoding='utf-8')


def test_positive_headline_retains_uncertainty(monkeypatch):
    from copy import deepcopy
    from app.application.outfit_review import review_feedback_v162 as feedback
    for state,unresolved,expected in [('alignment',[],'matches'),('unresolved',[],'old'),('alignment',[{'reason':'unclear'}],'old')]:
        base=dict(assessment=dict(inventory=[]),presentation=dict(summary='old',improvement='old',explanation='old'),
            review_assessment=dict(requirements=[],request=dict(unresolved=unresolved),objective_outcomes=[dict(state=state)],
                evidence_references={},appearance_evaluation=dict(dimensions=[],advice=[])))
        monkeypatch.setattr(feedback.previous,'_build',lambda *a:deepcopy(base))
        monkeypatch.setattr(feedback,'category_clarifications',lambda r:{})
        monkeypatch.setattr(feedback.previous.previous.baseline,'evaluate',lambda *a:dict(advice=[]))
        assert expected in feedback._build(None,None,None,{},None)['presentation']['summary']


def test_concise_advice():
    from app.application.outfit_review.review_feedback_v162 import advice_text
    rows=[dict(kind='conditional_objective_option',target='smart_casual',changed_attribute='style',garment_label=s)
          for s in ('white top','beige trousers')]
    text=advice_text(rows)
    assert 'white top and beige trousers' in text
    assert text.count('Keep your required details.')==1
