"""Disposable API/evidence controls. No real language/vision model execution."""
from copy import deepcopy
import pytest
from app.application.outfit_review import review_request as language,review_feedback as feedback
from app.application.outfit_review.attribute_applicability import applicable,presentation
from tests.test_outfit_review_active_student1 import active
from tests.test_outfit_review_local_pilot import env,upload,evaluate as old_evaluate
from tests.test_outfit_review_student1_evidence import source,no_execution
from tests.test_outfit_review_partial_appearance import data,evaluate,BASE


def event(context='review.athletic_activity',role='participant'):
    return dict(version='outfit-review-occasion-1.0.0',original_text='Playing a sport',context=context,role=role,dress_code=None,formality=None,grammar='CPU_CONTROL',interpretation_sha256='a'*64,requirements=[],activity_class='athletic_activity' if context.startswith('review.') else None)


@pytest.fixture
def interpreted(monkeypatch):
    from types import SimpleNamespace
    from app.application.outfit_review import partial_appearance
    monkeypatch.setattr(partial_appearance,'interpret_for_review',lambda raw:SimpleNamespace(**event(),model_dump=lambda **kw:event()))
    monkeypatch.setattr(partial_appearance,'goal_requirements',lambda raw:dict(state='interpreted',has_conditions=False))
    value=dict(version=language.VERSION,sources=dict(goal='Unit review',occasion='Playing a sport',requirements=''),intents=[],clauses=[],occasions=[dict(source=dict(field='occasion',start=0,end=15,text='Playing a sport'),interpretation=event())],unresolved=[],fully_interpreted=True,identity_sha256='b'*64)
    def interpret(goal,occasion,requirements):
        result=deepcopy(value);result['sources']=dict(goal=goal,occasion=occasion,requirements=requirements)
        for group in ('intents','clauses','occasions','unresolved'):
            for row in result[group]:
                field=row.get('source',{}).get('field','goal');raw=result['sources'][field]
                row['source']=dict(field=field,start=0,end=len(raw),text=raw)
                if group=='occasions':row['interpretation']['original_text']=raw
        result['fully_interpreted']=not result['unresolved']
        result['identity_sha256']=language.digest({k:v for k,v in result.items() if k!='identity_sha256'})
        return result
    monkeypatch.setattr(language,'interpret',interpret)
    return value


def body():return {**data(),'review_request_version':language.VERSION}


def condition(value='formal',*,role='all_selected',quantifier='all_present',attribute='style',operator='contains_any'):
    return dict(role=role,quantifier=quantifier,conditions=[dict(attribute=attribute,operator=operator,values=[value])])


def clause(groups,optional=None):
    return dict(source=dict(field='goal',start=0,end=11,text='Unit review'),document=dict(request={},grammar_version='CPU_COMPILED_CONTROL',revision='c'*64,hard_intent=dict(conditions=dict(groups=groups)),optional=optional))


def test_versioned_http_partial_saved_and_historical_identity_preserved(active,interpreted):
    value=body();before=deepcopy(value);result=evaluate(active,value)
    assessment=result['occasion_feedback']['review_assessment']
    assert result['occasion_feedback']['version']==feedback.VERSION
    assert assessment['category_signal']['garment_ids']==['shirt1']
    assert assessment['overall_suitability'] is None and assessment['request']['fully_interpreted']
    # 1.2 evaluates the confirmed relationship rather than repeating inventory.
    colour=next(d for d in assessment['appearance_evaluation']['dimensions'] if d['dimension']=='colour')
    assert colour['state']=='positive' and colour['evidence_refs']==['item1.colours','item2.colours']
    assert all(g['style']['state']=='unknown' for g in result['occasion_feedback']['assessment']['inventory'])
    assert value==before and evaluate(active,value)==result
    history=active[0].get(BASE+'/history').json();assert feedback.VERSION in str(history)
    old=evaluate(active,data());assert old['occasion_feedback']['version']!=feedback.VERSION


def test_explicit_style_requirement_conflict_is_specific_and_has_only_grounded_action(active,interpreted):
    interpreted['clauses']=[clause([condition()])]
    value=body()
    for g in value['garments']:g['style']=dict(state='observed',values=['sporty'])
    result=evaluate(active,value)['occasion_feedback'];assessment=result['review_assessment']
    assert assessment['requirements'][0]['disposition']=='supported_conflict'
    assert 'formal' in result['presentation']['explanation'] and 'conflicts' in result['presentation']['explanation']
    assert assessment['suggestions'][0]['kind']=='requirement_check'
    assert 'no replacement has been verified' in result['presentation']['improvement']
    assert result['presentation']['summary'].startswith('A stated requirement conflicts')


def test_unknown_material_is_not_replaced_by_a_sport_default(active,interpreted):
    interpreted['clauses']=[clause([condition('cotton',attribute='material')])]
    result=evaluate(active,body())['occasion_feedback'];row=result['review_assessment']['requirements'][0]
    assert row['truth'] is None and row['reason']=='unsupported_criteria'
    assert 'partial' in result['presentation']['summary'] and 'cannot be established' in result['presentation']['uncertainties'][-1]


def test_negation_or_and_same_member_scopes_are_preserved(active,interpreted):
    group=condition('sporty',role='upper',quantifier='none')
    group['conditions'].append(dict(attribute='pattern',operator='in',values=['striped','checked']))
    interpreted['clauses']=[clause([group])]
    value=body();upper,lower=value['garments']
    upper.update(style=dict(state='observed',values=['sporty']),pattern=dict(state='observed',values=['plain']))
    lower.update(style=dict(state='observed',values=['casual']),pattern=dict(state='observed',values=['striped']))
    result=evaluate(active,value)['occasion_feedback']['review_assessment']['requirements'][0]
    assert result['truth'] is True and result['quantifier']=='none'
    assert result['predicates']==group['conditions'] and result['applicable_items']==['item1']


def test_optional_wish_does_not_become_mandatory_failure(active,interpreted):
    optional=dict(role='upper',quantifier='exists',predicates=[dict(attribute='style',operator='contains_any',values=['formal'])])
    interpreted['clauses']=[clause([],optional)]
    value=body();value['garments'][0]['style']=dict(state='observed',values=['sporty'])
    result=evaluate(active,value)['occasion_feedback']
    assert result['review_assessment']['requirements'][0]['optional']
    assert not result['presentation']['summary'].startswith('A stated requirement conflicts')


@pytest.mark.parametrize('context',['everyday.shopping','academic.library_study','social.cafe_meetup','social.date'])
def test_existing_context_guidelines_are_reused_without_inventing_dress_codes(active,interpreted,context):
    interpreted['occasions'][0]['interpretation']=event(context,'unspecified')
    value=body()
    for g in value['garments']:g['style']=dict(state='observed',values=['casual'])
    result=evaluate(active,value)['occasion_feedback']['review_assessment']
    assert result['context']['policy'] and result['context']['policy']['sha256']
    assert result['context']['inferred_requirement'] is False and result['context']['venue_compliance'] is False
    assert result['category_signal'] is None


def test_broad_ceremonial_context_never_receives_sport_guidance(active,interpreted):
    interpreted['occasions'][0]['interpretation']=event('review.ceremonial_activity','guest')
    result=evaluate(active,body())['occasion_feedback']
    assert result['review_assessment']['category_signal'] is None
    assert 'sporty appearance cue' not in result['presentation']['explanation']


def test_improvement_request_does_not_force_change_or_harmony(active,interpreted):
    interpreted['intents']=[dict(kind='improvement',covered=True),dict(kind='colour_coordination',covered=True)]
    result=evaluate(active,body())['occasion_feedback']
    assert result['review_assessment']['suggestions']==[]
    assert 'No major appearance change' in result['presentation']['improvement']
    assert result['review_assessment']['appearance_evaluation']['source_policy']['human_validated'] is False
    assert 'not universal fashion rules' in str(result['presentation']['uncertainties'])


def test_missing_colours_have_exact_garment_clarification_and_alternatives_stay_uncertain(active,interpreted):
    interpreted['intents']=[dict(kind='colour_coordination',covered=True)]
    value=body();value['garments'][1]['colours']=dict(state='uncertain',values=['blue','grey'])
    result=evaluate(active,value)['occasion_feedback'];advice=result['review_assessment']['suggestions'][0]
    assert advice['garment_ids']==['lower2'] and advice['kind']=='clarify_colour'
    assert result['review_assessment']['colour_links']==[] and 'leave them Unknown' in advice['text']


def test_manual_inapplicable_sleeves_refuse_without_writes(active,interpreted):
    value=body();value['garments'][1]['sleeve_length']=dict(state='observed',values=['short'])
    client,store,_,photo,_,_=active;before=list(store.root.rglob('result.json'))
    response=client.post(f'{BASE}/photos/{photo}/evaluate',json=value)
    assert response.status_code==422 and 'not applicable' in response.text
    assert list(store.root.rglob('result.json'))==before


def test_formal_and_old_pilot_cannot_select_the_new_review_interpretation(env):
    client,store,_=env;photo=upload(client)
    for mode in ('quick','formal'):
        value=body();value['mode']=mode
        assert old_evaluate(client,photo,value).status_code==422
    assert not list(store.root.rglob('result.json'))


def test_applicability_is_separate_from_raw_prediction_and_unknown_role():
    raw={'neckline':{'value':'round'},'sleeve_length':{'value':'short'},'pattern':{'value':'plain'}};before=deepcopy(raw)
    view=presentation('lower',raw)
    assert raw==before and [r['applicable'] for r in view]==[False,False,True]
    assert not any(r['confirmed'] for r in view)
    assert applicable('neckline','unknown') is None and applicable('neckline','upper') is True
