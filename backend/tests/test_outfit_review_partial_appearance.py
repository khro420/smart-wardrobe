"""Disposable authenticated feedback checks. Semantic models are CPU test doubles."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from app.application.outfit_review import partial_appearance as policy
from tests.test_outfit_review_active_student1 import active
from tests.test_outfit_review_local_pilot import env,body
from tests.test_outfit_review_student1_evidence import source,no_execution

BASE='/api/v1/outfit-reviews/clothes'


@pytest.fixture
def semantics(monkeypatch):
    state=dict(activity_class='athletic_activity',role='participant',requirements=(),dress_code=None,formality=None)
    calls=[]
    def interpret(raw):
        calls.append(raw)
        if state.get('error'):raise ValueError('Ambiguous activity or role')
        result={k:v for k,v in state.items() if k!='error'}
        result.update(original_text=raw,context='review.'+state['activity_class'],version='outfit-review-occasion-1.1.0')
        return SimpleNamespace(**result,model_dump=lambda **kw:deepcopy(result))
    monkeypatch.setattr(policy,'interpret_for_review',interpret)
    monkeypatch.setattr(policy,'goal_requirements',lambda raw:dict(state='interpreted',has_conditions=False,requirements={}))
    return state,calls


def data():
    value=body();value.update(goal='Does this combination suit my activity?',occasion="I'm wearing this outfit to play volleyball.",requirements='',palette_goal='not_requested',style_goal='not_requested')
    value['garments'][0].update(category='jersey',colours=dict(state='observed',values=['black','red']),style=dict(state='unknown',values=[]))
    value['garments'][1].update(category='shorts',colours=dict(state='observed',values=['black']),style=dict(state='unknown',values=[]))
    value['occasion_review']=dict(goal_text=value['goal'],occasion_text=value['occasion'],requirements_text='',intended_style=None,requirements_state='none_known',dress_code=None,confirmed=True)
    return value


def evaluate(active,data):
    client,_,_,photo,_,_=active
    response=client.post(f'{BASE}/photos/{photo}/evaluate',json=data)
    assert response.status_code==200,response.text
    return response.json()


def test_unknown_style_allows_bounded_appearance_and_colour_links_saved_immutable(active,semantics):
    value=data();before=deepcopy(value);result=evaluate(active,value)
    actual=result['occasion_feedback'];extension=actual['partial_appearance']
    assert extension['state']=='partial' and extension['rule']==policy.POLICY
    assert extension['garment_ids']==['shirt1','lower2']
    assert extension['evidence_refs']==['item1.category','item1.role','item2.category','item2.role']
    assert extension['overall_suitability'] is None
    assert actual['assessment']['appearance_comparison']['truth'] is None
    assert 'Black is recorded' in actual['presentation']['colour_note']
    assert all(g['style']['state']=='unknown' for g in actual['assessment']['inventory'])
    assert 'physical suitability' in actual['presentation']['uncertainties'][0]
    assert value==before
    assert evaluate(active,value)==result
    assert len(semantics[1])==1  # Persisted identical request not reinterpreted.
    history=active[0].get(BASE+'/history').json()
    assert policy.VERSION in str(history)


@pytest.mark.parametrize('change', ['spectator','ceremony','missing_short','unknown_type','ambiguous','requirements'])
def test_no_rule_leak_or_unknown_as_match(active,semantics,change):
    state,_=semantics;value=data()
    if change=='spectator':state['role']='spectator'
    if change=='ceremony':state['activity_class']='ceremonial_activity'
    if change=='missing_short':value['garments']=value['garments'][:1]
    if change=='unknown_type':value['garments'][1]['category']='unknown'
    if change=='ambiguous':state['error']=True
    if change=='requirements':state['requirements']=('Required black shirt',)
    result=evaluate(active,value)['occasion_feedback']
    assert result['partial_appearance']['state']!='partial'
    assert result['partial_appearance']['rule'] is None
    assert result['assessment']['overall_suitability_verdict'] is None


def test_explicit_formal_conflict_keeps_original_decision_and_never_calls_fallback(active,semantics):
    value=data()
    for g in value['garments']:g['style']=dict(state='observed',values=['sporty'])
    value['requirements']='formal'
    value['occasion_review'].update(requirements_text='formal',requirements_state='code_only',dress_code='formal')
    result=evaluate(active,value)['occasion_feedback']
    assert result['assessment']['styling_assessment']=='recorded_requirement_mismatch'
    assert result['assessment']['appearance_comparison']['truth'] is False
    assert result['partial_appearance']['state']=='not_applied' and semantics[1]==[]


def test_conditions_in_goal_never_substituted_by_sport_default(active,semantics,monkeypatch):
    monkeypatch.setattr(policy,'goal_requirements',lambda raw:dict(state='interpreted',has_conditions=True,requirements={'style':['formal']}))
    value=data();value['goal']='I require a formal outfit.';value['occasion_review']['goal_text']=value['goal']
    result=evaluate(active,value)['occasion_feedback']
    assert result['partial_appearance']['state']=='requirements_unassessed'
    assert result['partial_appearance']['overall_suitability'] is None


def test_uninterpreted_goal_is_not_declared_covered(active,semantics,monkeypatch):
    monkeypatch.setattr(policy,'goal_requirements',lambda raw:dict(state='unassessed',requirements=None))
    result=evaluate(active,data())['occasion_feedback']
    assert 'not been fully assessed' in result['presentation']['uncertainties'][-1]


def test_local_historical_pilot_uses_original_builder_and_version(env,semantics):
    from tests.test_outfit_review_local_pilot import upload,evaluate as old_evaluate
    client,store,_=env;photo=upload(client)
    response=old_evaluate(client,photo,data());assert response.status_code==200,response.text
    assert response.json()['occasion_feedback']['version']=='interactive-occasion-pilot-e14b-0.1.0'
    assert 'partial_appearance' not in response.json()['occasion_feedback'] and semantics[1]==[]
