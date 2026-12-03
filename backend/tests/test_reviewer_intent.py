"""Frozen Reviewer intent cases. Genuine NLP is opt-in and runs through admission."""
import os

import pytest

from tests.test_shared_occasion_end_to_end import configure_review, image, review_body

APPEARANCES = ('casual', 'sporty', 'smart casual', 'formal', 'classic', 'minimal', 'streetwear', 'vintage')
OBJECTIVES = [
    *((f'I want to look {style}.', 'appearance', style.replace(' ', '_')) for style in APPEARANCES),
    ('Does this outfit look vintage?', 'appearance', 'vintage'),
    ("I'm aiming for a vintage look.", 'appearance', 'vintage'),
    ('I would like a more vintage appearance.', 'appearance', 'vintage'),
    ('I want to dress in a vintage style.', 'appearance', 'vintage'),
    ('Do my colours match?', 'palette_goal', 'coordination'),
    ('Do these colours go well together?', 'palette_goal', 'coordination'),
    ('Is the colour combination coordinated?', 'palette_goal', 'coordination'),
    ('I want my colours to contrast.', 'palette_goal', 'intentional_contrast'),
    ("I'm aiming for contrasting colours.", 'palette_goal', 'intentional_contrast'),
    ('Does this outfit achieve intentional colour contrast?', 'palette_goal', 'intentional_contrast'),
    ('Do my clothes match in style?', 'style_goal', 'continuity'),
    ('Is the styling consistent?', 'style_goal', 'continuity'),
    ('Do these garments share a similar style?', 'style_goal', 'continuity'),
    ('I want contrasting styles.', 'style_goal', 'intentional_contrast'),
    ("I'm intentionally mixing different styles.", 'style_goal', 'intentional_contrast'),
    ('Does this outfit achieve a deliberate style contrast?', 'style_goal', 'intentional_contrast'),
    ('The dress code is formal.', 'dress_code', 'formal'),
    ('The event requires smart casual clothing.', 'dress_code', 'smart_casual'),
    ('I was told to dress casually.', 'dress_code', 'casual'),
    ("I don't know the dress code.", 'requirements_state', 'unknown'),
    ("I'm unsure what clothing is required.", 'requirements_state', 'unknown'),
    ('I received conflicting clothing instructions.', 'requirements_state', 'conflicting'),
    ('I know of no clothing requirements.', 'requirements_state', 'none_known'),
    ("I don't want to look vintage.", 'excluded_appearance', 'vintage'),
    ('The dress code is vintage.', 'dress_code', 'vintage'),
]


@pytest.mark.parametrize('question,axis,value', OBJECTIVES)
def test_objective_source(question, axis, value):
    from app.application.outfit_review.review_request_v14 import objective

    assert objective(question) == (axis, value)


@pytest.mark.parametrize('question', [
    'I must wear a vintage shirt.', 'My trousers must be vintage.',
    'My friend wants to look vintage.', 'If the dress code is formal, can I wear shorts?',
    'I must not wear a collared shirt.', 'Does my vintage shirt go with these trousers?',
])
def test_preserves_other_scope(question):
    from app.application.outfit_review.review_request_v14 import objective

    assert objective(question) is None


CASES = [
    ("I'm attending a presentation and I want to look smart casual.", 'academic.presentation', ['appearance'], None, False),
    ("I'm going shopping and I want my colours to contrast.", 'everyday.shopping', ['palette_goal'], None, False),
    ("I'm attending a job interview and I must wear black trousers.", 'professional.job_interview', [], True, False),
    ("I'm attending a wedding as a guest, I want to look smart casual, and I must wear a white shirt.", 'ceremony.wedding', ['appearance'], True, False),
    ('Do my clothes match in style, and are the colours coordinated?', None, ['style_goal', 'palette_goal'], None, False),
    ("I'm going to a presentation, the dress code is smart casual, but I don't know whether shorts are allowed.", 'academic.presentation', ['dress_code', 'requirements_state'], None, True),
    ('I must not wear a collared shirt.', None, [], 'unknown', False),
    ('I want to look vintage. I want to look sporty.', None, ['appearance', 'appearance'], None, True),
    ("I'm heading out for some retail therapy.", 'everyday.shopping', [], None, False),
    ('Is this outfit suitable for going shopping?', 'everyday.shopping', [], None, False),
    ('I want to look vintage.', None, ['appearance'], None, False),
    ('The dress code is formal.', None, ['dress_code'], None, False),
]


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_REVIEWER_INTENT_CPU') != 'true', reason='Guarded genuine CPU models')
@pytest.mark.parametrize('question,context,axes,truth,clarify', CASES)
def test_authenticated_intent_assessment(monkeypatch, tmp_path, question, context, axes, truth, clarify):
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
    prefix = '/api/v1/outfit-reviews/clothes'
    assert client.get(prefix+'/capabilities').status_code == 401
    client.headers['Authorization'] = 'Bearer '+issue_access_token('disposable-intent-check')
    configure_review(monkeypatch, tmp_path)
    monkeypatch.setenv(review_dispatch.OVERRIDE, review_dispatch.INTENT)
    caps = client.get(prefix+'/capabilities')
    assert caps.json()['request_feedback_version'] == 'active-review-request-feedback-1.6.0'
    photo = client.post(prefix+'/photos', files={'file':('control.png', image(), 'image/png')}, data={'permission':'true'})
    assert photo.status_code == 201, photo.text
    data = review_body(question, 'casual')
    data['review_request_version'] = review_dispatch.INTENT
    response = client.post(prefix+'/photos/'+photo.json()['id']+'/evaluate', json=data)
    assert response.status_code == 200, response.text
    result = response.json()['occasion_feedback']
    assessment = result['review_assessment']
    request = assessment['request']
    assert [x['interpretation']['context'] for x in request['occasions']] == ([context] if context else [])
    assert [x['axis'] for x in request['review_objectives']] == axes
    assert bool(request['unresolved']) is clarify, request['unresolved']
    requirements = assessment['requirements']
    assert [x['truth'] for x in requirements] == ([] if truth is None else [None if truth == 'unknown' else truth])
    if os.getenv('SMART_WARDROBE_REVIEWER_INTENT_EVIDENCE'):
        import hashlib, json
        from pathlib import Path
        path = Path(os.environ['SMART_WARDROBE_REVIEWER_INTENT_EVIDENCE'])
        path.mkdir(parents=True, exist_ok=True)
        (path/(hashlib.sha256(question.encode()).hexdigest()+'.json')).write_text(
            json.dumps(dict(input=data, result=result), indent=2), encoding='utf-8')
    assert result['presentation']['explanation']
    if 'appearance' in axes and not clarify:
        assert any(x['dimension']=='appearance' and x['evidence_refs'] for x in assessment['appearance_evaluation']['dimensions'])


@pytest.mark.parametrize('question,axis,target', OBJECTIVES)
@pytest.mark.skipif(os.getenv('SMART_WARDROBE_REVIEWER_INTENT_CPU') != 'true', reason='Guarded genuine CPU models')
def test_genuine_objective_interpretation(question, axis, target):
    from app.application.outfit_review import review_request_v14 as language

    result = language.interpret(question, '', '')
    assert [(r['axis'], r['value']) for r in result['review_objectives']] == [(axis, target)]
    assert not result['clauses']
    language.validate(result, result['sources'])


def test_unknown_and_multilabel_evidence():
    from app.application.outfit_review.review_feedback_v16 import compare

    garment = dict(id='upper', role='upper', style=dict(state='unknown', values=[]))
    row = dict(axis='appearance', value='vintage', source=dict(field='goal', start=0, end=1, text='x'))
    refs = {'item1.role':dict(state='confirmed', value=['upper'], garment_ids=['upper'])}
    assert compare(row, [garment], refs)['state'] == 'unresolved'
    garment['style'] = dict(state='uncertain', values=['vintage'])
    refs['item1.style'] = dict(state='uncertain', value=['vintage'], garment_ids=['upper'])
    assert compare(row, [garment], refs)['state'] == 'unresolved'
    garment['style'] = dict(state='observed', values=['casual', 'sporty'])
    refs['item1.style'] = dict(state='confirmed', value=['casual', 'sporty'], garment_ids=['upper'])
    assert compare(row, [garment], refs)['state'] == 'unresolved'
    row['value'] = 'sporty'
    assert compare(row, [garment], refs)['state'] == 'alignment'


def test_dispatch_is_additive(monkeypatch):
    from app.application.outfit_review import review_dispatch as dispatch, review_feedback_v152, review_feedback_v16

    monkeypatch.setenv(dispatch.OVERRIDE, dispatch.SHOPPING)
    with pytest.raises(ValueError):
        dispatch.resolve(dispatch.INTENT)
    monkeypatch.setenv(dispatch.OVERRIDE, dispatch.INTENT)
    assert dispatch.resolve(dispatch.SHOPPING) == (review_feedback_v152.build, review_feedback_v152.VERSION)
    assert dispatch.resolve(dispatch.INTENT) == (review_feedback_v16.build, review_feedback_v16.VERSION)

def test_explicit_requirement_has_priority(monkeypatch):
    from copy import deepcopy
    from app.application.outfit_review import review_feedback_v16 as feedback

    value = dict(version='old', presentation=dict(summary='Requirement conflict', explanation='A required garment is absent.',
                 improvement='Check the requirement.'),
                 assessment=dict(inventory=[]),
                 review_assessment=dict(version='old',
                 request=dict(review_objectives=[dict(axis='appearance', value='vintage', status='understood', source={})], unresolved=[]),
                 requirements=[dict(truth=False, optional=False)], evidence_references={},
                 appearance_evaluation=dict(dimensions=[], overall='Requirement conflict')))
    monkeypatch.setattr(feedback.baseline, '_build', lambda *a, **k: deepcopy(value))
    monkeypatch.setattr(feedback, 'compare', lambda *a: dict(state='tension', text='The look differs.'))
    result = feedback._build(None, None, None, {}, None)
    assert result['presentation']['summary'] == 'Requirement conflict'
    assert result['review_assessment']['requirements'][0]['truth'] is False
