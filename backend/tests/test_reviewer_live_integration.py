"""Actual authenticated routes/assessment, retained NLP, disposable storage.

No final response double, live-data write or learned model execution.
"""
import json
from pathlib import Path
from copy import deepcopy
import pytest
from tests.test_outfit_review_request_feedback import active,env,source,no_execution
from tests.reviewer_live_integration_controls import controls
from app.application.outfit_review import review_request_consolidated as reader,review_dispatch

CASES=controls();pytestmark=pytest.mark.usefixtures('no_execution')

@pytest.mark.parametrize('case',CASES,ids=lambda r:r['id'])
def test_retained_manual_inputs_reach_actual_assessment_and_serialized_response(active,monkeypatch,case):
    from tests.test_outfit_review_request_corrections import formal_body
    from tests.test_outfit_review_request_feedback import evaluate
    value=formal_body();known=CASES[0]
    value.update(case['sources'],garments=deepcopy(known['garments']),layers=deepcopy(known['layers']),review_request_version=reader.VERSION)
    value['occasion_review'].update(goal_text=value['goal'],occasion_text=value['occasion'],requirements_text=value['requirements'],requirements_state='unresolved' if value['requirements'] else 'none_known',dress_code=None)
    monkeypatch.setenv(review_dispatch.OVERRIDE,reader.VERSION)
    def captured(*sources):
        assert sources==tuple(case['sources'][f] for f in ('goal','occasion','requirements'))
        return deepcopy(case['request'])
    monkeypatch.setattr(reader,'interpret',captured)
    response=evaluate(active,value);actual=response['occasion_feedback'];a=actual['review_assessment'];p=actual['presentation'];ev=a['appearance_evaluation'];dims={d['dimension']:d for d in ev['dimensions']}
    assert actual['version']=='active-review-request-feedback-1.4.0' and a['request']==case['request']
    assert actual['assessment']['source_binding']['goal']==value['goal']
    assert response['human_validation_credit']==0 and ev['scores'] is None
    assert 'Tell me which occasion' not in json.dumps(p)
    if case['id']=='M01':assert {'colour','style'}<=dims.keys() and dims['style']['state']=='mixed'
    if case['id']=='M02':assert dims['style']['state']=='mixed' and 'formal' in p['explanation'] and 'sporty' in p['explanation'] and 'not enough confirmed' not in p['summary']
    if case['id']=='M03':assert a['request']['occasions'][0]['interpretation']['context']=='social.cafe_meetup' and 'cafe' in p['explanation']
    if case['id']=='M04':assert a['request']['occasions'][0]['interpretation']['role']=='presenter' and 'professional appearance' in p['explanation'] and 'shorts give it a more relaxed' in p['explanation']
    if case['id']=='M05':assert 'more coordinated' in p['explanation'] and 'formal direction of the shirt' in p['improvement'] and 'hypothetical' in p['improvement']
    if case['id']=='M06':
        assert ev['restriction_bindings'][0]['garment_ids']==['student1-2']
        assert not any('student1-2' in r.get('garment_ids',[]) for r in ev['advice'])
        assert 'formal' in p['explanation'] and 'keep' in p['explanation']
    if case['id']=='M07':
        row=a['requirements'][0];assert row['optional'] and row['truth'] is False
        assert row['applicable_items']==['item2'] and 'black' in row['text'] and 'grey' in row['text']
        assert 'optional preference is not met' in p['summary'] and 'not a mandatory failure' in p['improvement']
    if case['id']=='DEV08':assert {'colour','style','appearance_target'}<=dims.keys() and 'more formal' in p['explanation']
    if case['id']=='DEV09':assert a['request']['unresolved'] and 'fit' in p['improvement'].lower()
    if case['id']=='DEV10':assert a['requirements'][0]['truth'] is False and 'conflict' in p['summary']
    assert evaluate(active,value)==response
    # Real HTTP serializer, saved result and source binding stay consistent.
    saved=list(active[1].root.rglob('result.json'));assert len(saved)==1
    stored=json.loads(saved[0].read_text(encoding='utf8'))
    assert stored['occasion_feedback']['presentation']==p
    assert stored['occasion_feedback']['review_assessment']['request']==case['request']


def test_manual_optional_interpretation_agrees_with_frozen_S08_without_new_NLP():
    from app.application.outfit_review.review_semantic_comparison import request_ast,ast_equal
    data=json.loads((Path(__file__).parent/'fixtures/reviewer_live_integration_exposed.json').read_text(encoding='utf8'))
    manual=next(r for r in data['cases'] if r['id']=='M07');fresh=data['S08_reference']
    assert manual['sources']==fresh['sources']
    assert ast_equal(request_ast(manual['request']),request_ast(fresh['request']))
    assert manual['request']['fully_interpreted'] and fresh['request']['fully_interpreted']
    assert all(c['document']['hard_intent'] is None and c['document']['optional'] for c in manual['request']['clauses'])
