"""Natural language and grounded hypothetical options; no new model execution."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from tests.test_outfit_review_request_feedback import no_execution,active,env,source
from tests.test_reviewer_comprehensive_feedback import setup,fixture,FIXTURES
from tests.reviewer_practical_controls import controls
from tests.test_outfit_review_request_understanding import parsed
from app.application.outfit_review import review_feedback_v141 as feedback,review_request_v121 as reader,review_feedback_v14,review_dispatch

pytestmark=pytest.mark.usefixtures('no_execution');CASES=controls()

def assessment_for(row,monkeypatch):
    from app.development.outfit_review_pilot import occasion_view
    request=deepcopy(row['request']);_,inventory,refs,data=setup(fixture('formal_shirt_sporty_shorts'))
    inventory=deepcopy(row['garments'])
    for n,g in enumerate(inventory,1):
        for field in ('category','role','colours','style','pattern'):
            v=g[field];refs[f'item{n}.{field}']=dict(state='confirmed' if not isinstance(v,dict) or v['state']=='observed' else v['state'],value=v['values'] if isinstance(v,dict) else [v],garment_ids=[g['id']])
    data.update(row['sources'],garments=deepcopy(inventory),layers=row['layers'])
    initial=dict(assessment=dict(inventory=inventory,fixture_references=refs,styling_assessment='not_assessable',appearance_comparison=dict(target_style=None,truth=None),e6=dict(relationships=[])),presentation={})
    monkeypatch.setattr(occasion_view,'real_feedback',lambda *a:deepcopy(initial))
    return feedback.build(None,None,None,data,'f'*64,request_reader=SimpleNamespace(interpret=lambda *a:deepcopy(request),validate=reader.validate))

@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_eight_actual_cases_answer_the_question_without_technical_prose(monkeypatch,row):
    original=deepcopy(row);result=assessment_for(row,monkeypatch);p=result['presentation'];a=result['review_assessment'];e=a['appearance_evaluation'];text=' '.join([p['summary'],p['explanation'],p['improvement']]).lower()
    assert row==original and result['version']==feedback.VERSION and a['request']==row['request']
    assert e['scores'] is None
    for phrase in ['recorded details','confirmed style labels','appearance direction','identified garment','criteria assessed','hypothetical counterpart','requirement predicate','certify event compliance','shorts (shorts)']:assert phrase not in text
    for advice in e['advice']:
        assert advice['hypothetical'] and advice['verified_alternative'] is False and advice['policy_version']==feedback.POLICY_VERSION
        assert set(advice['garment_ids'])<={g['id'] for g in row['garments']}
        assert all(r in a['evidence_references'] and a['evidence_references'][r]['state']=='confirmed' for r in advice['evidence_refs'])
    if row['id']=='P01':assert 'relaxed look' in p['summary'] and 'casual' in text and 'sporty' in text
    if row['id']=='P02':assert 'relaxed' in p['summary'] and 'not enough' not in p['summary']
    if row['id']=='P03':assert 'relaxed outing' in p['summary']
    if row['id']=='P04':assert 'too casual' in p['summary'] and 'trousers' in p['improvement']
    if row['id']=='P05':assert 'casual T-shirt' in p['improvement']
    if row['id']=='P06':assert 'colour_coordination' in {r['kind'] for r in a['request']['intents']} and not a['request']['unresolved'] and 'white' in text and 'formal' in text
    if row['id']=='P07':assert 'smarter shirt' in p['improvement'] and 'sporty touch' in p['improvement'] and all('student1-2' not in d['garment_ids'] for d in e['advice'])
    if row['id']=='P08':assert 'black rather than grey' in p['summary'] and 'not a requirement' in p['summary'] and 'consider grey shorts' in p['improvement']

@pytest.mark.parametrize('case',FIXTURES,ids=lambda r:r['id'])
@pytest.mark.parametrize('intent',['general_appearance','colour_coordination','style_relationship','pattern_relationship','improvement'])
def test_existing_diverse_inventories_preserve_evidence_and_states(case,intent):
    args=setup(case,intent);before=deepcopy(args);old=review_feedback_v14.evaluate(*args);new=feedback.evaluate(*args)
    assert args==before and feedback.evaluate(*args)==new and new['scores'] is None
    assert [(d['dimension'],d['state'],d['garment_ids']) for d in new['dimensions']]==[(d['dimension'],d['state'],d['garment_ids']) for d in old['dimensions']]
    unknown={g['id'] for g in args[1] if g['style']['state']!='observed'}
    for advice in new['advice']:assert not unknown.intersection(advice['garment_ids']) if advice['dimension'] in ('style','appearance_target') else True

@pytest.mark.parametrize('axis',['colours','colors','styles','patterns'])
def test_inflected_axis_binding_handles_a_noisy_tag_without_external_subjects(axis):
    text=f'Do the {axis} match?';rows=[('AUX','do','aux',3),('DET','the','det',2),('VERB',axis,'nsubj',3),('VERB','match','ROOT',3),('PUNCT','?','punct',3)]
    doc=parsed(text,rows,3)
    value=reader.interpret(text,'','',parser=lambda _:doc,classifier=lambda _:dict(source=text,source_sha256=reader.digest(text),hypotheses_sha256=reader.digest(reader.source.semantics.HYPOTHESES),entailed=[]))
    assert value['fully_interpreted'] and not value['clauses']

@pytest.mark.parametrize('raw',['Do the car colours match?','Do her colours match?','Do the colours match if I buy a jacket?','What colours match?'])
def test_source_only_rebind_cannot_swallow_other_subjects_or_conditions(raw):
    value=deepcopy(CASES[5]['request']);value['sources']=dict(goal=raw,occasion='',requirements='');span=dict(field='goal',start=0,end=len(raw),text=raw)
    value.update(intents=[],clauses=[],occasions=[],comparison_scopes=[],appearance_targets=[],restrictions=[],components=[],semantic_evidence=[],unresolved=[dict(kind='appearance_scope',reason='Control',source=span)],fully_interpreted=False)
    value['identity_sha256']=reader.digest({k:v for k,v in value.items() if k!='identity_sha256'})
    assert not reader.bind_current_axes(value)['fully_interpreted']

def test_historical_versions_and_rollback_remain_available(monkeypatch):
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PRACTICAL)
    assert review_dispatch.resolve(reader.VERSION)[1]==feedback.VERSION
    assert review_dispatch.resolve(review_dispatch.CANDIDATE)[1]=='active-review-request-feedback-1.4.0'
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CANDIDATE)
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)

@pytest.mark.parametrize('row',CASES,ids=lambda r:r['id'])
def test_real_authenticated_disposable_path_uses_new_feedback_and_exact_sources(active,monkeypatch,row):
    from tests.test_outfit_review_request_corrections import formal_body
    from tests.test_outfit_review_request_feedback import evaluate
    value=formal_body();value.update(row['sources'],garments=deepcopy(row['garments']),layers=deepcopy(row['layers']),review_request_version=reader.VERSION)
    value['occasion_review'].update(goal_text=value['goal'],occasion_text=value['occasion'],requirements_text=value['requirements'],requirements_state='none_known')
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.PRACTICAL)
    monkeypatch.setattr(reader,'interpret',lambda *a:deepcopy(row['request']))
    result=evaluate(active,value);assert result['occasion_feedback']['version']==feedback.VERSION
    assert result['occasion_feedback']['review_assessment']['request']==row['request']
    assert evaluate(active,value)==result


@pytest.mark.parametrize('case',['A049','A050','A051','A052','A053','A055','A056','A057','A058','A059','A063','A064'])
def test_requirement_truth_strength_and_same_member_groups_survive_natural_wording(case,monkeypatch):
    from tests.test_reviewer_consolidated import retained,ROWS
    request,_=retained(case);row=deepcopy(CASES[0]);row.update(sources=ROWS[case]['sources'],request=reader.replay_retained(request))
    result=assessment_for(row,monkeypatch);a=result['review_assessment'];requirements=a['requirements'];e=a['appearance_evaluation']
    assert requirements and e['scores'] is None
    if any(not r['optional'] for r in requirements):assert not e['advice']
    if any(not r['optional'] and r['truth'] is False for r in requirements):assert 'does not meet' in e['overall']
    if any(not r['optional'] and r['truth'] is None for r in requirements):assert 'cannot check' in e['overall']
    for dimension in e['dimensions']:
        if dimension['dimension']=='requirements':
            original=next(r for r in requirements if r['identity_sha256']==dimension['requirement_identity'])
            assert dimension['state']==('unresolved' if original['truth'] is None else 'positive' if original['truth'] else 'tension')
            assert dimension['optional']==original['optional']
    if case=='A053':assert 'skirt or trousers' in result['presentation']['explanation']
    if case=='A064':assert 'primary colour' in result['presentation']['explanation'] and 'not verified' in result['presentation']['explanation']


def test_partial_query_clarification_does_not_block_independent_safe_improvement(monkeypatch):
    row=deepcopy(CASES[4]);r=row['request'];s=r['intents'][0]['source']
    r['unresolved']=[dict(kind='appearance_scope',source=s,reason='Independent unclear question')];r['fully_interpreted']=False
    r['identity_sha256']=reader.digest({k:v for k,v in r.items() if k!='identity_sha256'})
    result=assessment_for(row,monkeypatch)
    assert result['review_assessment']['appearance_evaluation']['advice']
    assert result['review_assessment']['appearance_evaluation']['clarifications']
    r['unresolved'][0]['kind']='requirement';r['identity_sha256']=reader.digest({k:v for k,v in r.items() if k!='identity_sha256'})
    assert not assessment_for(row,monkeypatch)['review_assessment']['appearance_evaluation']['advice']


@pytest.mark.parametrize('style',['formal','casual','sporty','classic','minimal','vintage','smart_casual','streetwear'])
def test_existing_named_style_options_never_target_a_protected_piece(style):
    args=setup(fixture('formal_shirt_sporty_shorts'),'style_transformation');request=args[0]['request'];s=request['intents'][0]['source']
    request.update(appearance_targets=[dict(style=style,value=style,direction='more',kind='style',mandatory=False,source=s,scope=dict(kind='whole_outfit',selectors=[]))],restrictions=[dict(kind='keep_garment',source=s,state='pending_inventory_binding',selectors=[dict(category='shorts',role='lower')],reference_attributes=[])])
    result=feedback.evaluate(*args)
    for advice in result['advice']:assert args[1][1]['id'] not in advice['garment_ids']
    assert not any('fit' in advice['text'] or 'fabric' in advice['text'] for advice in result['advice'])


def test_formal_classic_style_mix_is_not_misdescribed_as_relaxed():
    args=setup(fixture('formal_shirt_trousers'),'style_relationship');g=args[1][1];g['style']['values']=['classic'];args[2]['item2.style']['value']=['classic']
    result=feedback.evaluate(*args)
    assert 'relaxed' not in result['overall'] and all('relaxed' not in d['text'] for d in result['dimensions'])


def test_member_scoped_style_goal_cannot_suggest_changing_an_unrequested_garment():
    args=setup(fixture('formal_shirt_sporty_shorts'),'style_transformation');s=args[0]['request']['intents'][0]['source']
    args[0]['request']['appearance_targets']=[dict(style='casual',value='casual',direction='more',kind='style',mandatory=False,source=s,scope=dict(kind='members',selectors=[dict(category='shirt',role='upper')]))]
    result=feedback.evaluate(*args)
    assert result['advice'] and all(a['garment_ids']==[args[1][0]['id']] for a in result['advice'])


@pytest.mark.parametrize('role',['participant','spectator'])
def test_sporty_feedback_answers_the_actual_activity_role(role):
    case=deepcopy(fixture('formal_shirt_sporty_shorts'))
    for g in case['garments']:g['style']=dict(state='observed',values=['sporty'])
    args=setup(case,'occasion_appearance',dict(context='review.athletic_activity',role=role,activity_class='athletic_activity',original_text='Synthetic sport activity'))
    value=feedback.evaluate(*args)
    assert ('watching' if role=='spectator' else 'sporty look for your activity') in value['overall']
    assert 'performance' not in value['overall'] and value['scores'] is None
