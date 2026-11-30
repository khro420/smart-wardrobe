"""Exposed source replay and synthetic controls, never fresh NLP accuracy."""
from pathlib import Path
from copy import deepcopy
import json
import pytest
from app.application.outfit_review import review_request_hybrid as reader,review_feedback_v14 as feedback,review_intent_semantics
from tests.reviewer_hybrid_controls import replay
from tests.test_reviewer_comprehensive_feedback import setup,fixture
from tests.test_outfit_review_request_understanding import parsed
from tests.test_outfit_review_request_feedback import no_execution

pytestmark=pytest.mark.usefixtures('no_execution')
ROWS={r['id']:r for r in json.loads((Path(__file__).parent/'fixtures/reviewer_hybrid_exposed.json').read_text())['cases']}


@pytest.mark.parametrize('row',list(ROWS.values()),ids=lambda r:r['id'])
def test_retained_source_identity_and_coverage_remain_valid(row):
    value=replay(row)['actual'];assert reader.validate(value,row['sources'])==value
    for scope in value['comparison_scopes']:
        for selector in scope['selectors']:
            s=selector['source'];assert row['sources'][s['field']][s['start']:s['end']]==s['text']


@pytest.mark.parametrize('case,kind',[
    ('C001','general_appearance'),('C013','colour_coordination'),('C016','colour_coordination'),('C017','style_relationship'),('C019','style_relationship'),
    ('C030','improvement'),('C063','general_appearance'),('C064','layering_relationship'),('B033','pattern_relationship'),('B095','layering_relationship')])
def test_ordinary_appearance_has_no_lexical_coverage_gate(case,kind):
    value=replay(ROWS[case])['actual'];assert value['fully_interpreted']
    assert kind in {r['kind'] for r in value['intents'] if r['covered']}


@pytest.mark.parametrize('case',['B106','C040','C070','C071','C072'])
def test_semantic_prediction_never_grants_unsupported_authority(case):
    value=replay(ROWS[case])['actual'];assert not value['fully_interpreted'] and value['unresolved']


@pytest.mark.parametrize('case',['B079','B083','B084','C053'])
def test_global_contradiction_retains_conditions_and_clarification(case):
    value=replay(ROWS[case])['actual'];assert value['clauses'] and value['unresolved'] and not value['fully_interpreted']


def test_relative_preference_does_not_become_an_absolute_optional_label():
    value=replay(ROWS['C027'])['actual'];assert value['fully_interpreted'] and value['clauses']==[]
    assert value['appearance_targets'][0]['style']=='sporty' and value['appearance_targets'][0]['direction']=='more'


@pytest.mark.parametrize('case,context,role',[('B007','everyday.shopping','unspecified'),('C051','everyday.shopping','unspecified'),('C009','academic.presentation','presenter'),('C011','professional.job_interview','interviewer'),('B014','academic.presentation','attendee')])
def test_registered_context_and_source_role_survive(case,context,role):
    value=replay(ROWS[case])['actual'];assert value['fully_interpreted']
    assert any(e['interpretation']['context']==context and e['interpretation']['role']==role for e in value['occasions'])


def test_universal_and_category_or_scope_remain_typed():
    for case in ['C047','C048']:
        value=replay(ROWS[case])['actual'];assert value['fully_interpreted']
        groups=[g for c in value['clauses'] for g in c['document']['hard_intent']['conditions']['groups']]
        if case=='C047':assert groups[0]['role']=='lower' and groups[0]['quantifier']=='exists' and set(groups[0]['conditions'][0]['values'])=={'shorts','skirt'}
        else:assert groups[0]['role']=='all_selected' and groups[0]['quantifier']=='all_present' and groups[0]['conditions'][0]['values']==['plain']


def test_while_keeping_is_an_explicit_restriction_not_a_palette_requirement():
    value=replay(ROWS['B076'])['actual'];assert value['fully_interpreted']
    assert value['restrictions'][0]['kind']=='keep_garment' and value['restrictions'][0]['selectors'][0]['category']=='trousers'
    assert any(a['attribute']=='primary_colour' and a['value']=='black' for a in value['restrictions'][0]['reference_attributes'])
    assert value['clauses']==[]
    args=setup(fixture('formal_shirt_trousers'),'improvement');args[0]['request']=value
    result=feedback.evaluate(*args)
    assert result['restriction_bindings'][0]['state']=='bound' and result['restriction_bindings'][0]['garment_ids']==[args[1][1]['id']]


def test_scoped_colour_comparison_excludes_unrequested_garment_and_preserves_aliases():
    args=setup(fixture('formal_shirt_trousers'),'colour_coordination')
    third=deepcopy(args[1][0]);third.update(id='other-garment',category='jacket',role='outerwear',colours=dict(state='observed',values=['orange']))
    args[1].append(third)
    for key,value in list(args[2].items()):
        if key.startswith('item1.'):
            ref=deepcopy(value);ref['garment_ids']=[third['id']]
            if key.endswith('.colours'):ref['value']=['orange']
            if key.endswith('.category'):ref['value']=['jacket']
            if key.endswith('.role'):ref['value']=['outerwear']
            args[2][key.replace('item1.','item3.')]=ref
    source=args[0]['request']['intents'][0]['source']
    args[0]['request']['comparison_scopes']=[dict(kind='selected_members',kinds=['colour_coordination'],source=source,selectors=[dict(category='shirt',role='upper'),dict(category='trousers',role='lower')])]
    result=feedback.evaluate(*args);row=next(r for r in result['dimensions'] if r['dimension']=='colour')
    assert third['id'] not in row['garment_ids'] and set(row['evidence_refs'])=={'item1.colours','item2.colours'}


def test_missing_pair_member_cannot_silently_compare_whole_outfit():
    args=setup(fixture('formal_shirt_trousers'),'colour_coordination');s=args[0]['request']['intents'][0]['source']
    args[0]['request']['comparison_scopes']=[dict(kind='selected_members',kinds=['colour_coordination'],source=s,selectors=[dict(category='skirt',role='lower'),dict(category='shirt',role='upper')])]
    result=feedback.evaluate(*args);row=next(r for r in result['dimensions'] if r['dimension']=='colour')
    assert row['state']=='unresolved' and not row['garment_ids'] and 'partial' in result['overall']


def test_protected_member_has_no_change_advice_and_no_invented_replacement():
    args=setup(fixture('formal_shirt_sporty_shorts'),'improvement');s=args[0]['request']['intents'][0]['source']
    args[0]['request']['restrictions']=[dict(kind='keep_garment',source=s,state='pending_inventory_binding',selectors=[dict(category='shorts',role='lower')],reference_attributes=[])]
    result=feedback.evaluate(*args)
    assert result['restriction_bindings'][0]['state']=='bound'
    assert not any(args[1][1]['id'] in r.get('garment_ids',[]) for r in result['advice'])
    assert result['scores'] is None


def test_semantic_predictions_cannot_swallow_a_mandatory_condition_or_exception():
    for text,rows,root in [
        ('I need cotton trousers.', [('PRON','I','nsubj',1),('VERB','need','ROOT',1),('NOUN','cotton','compound',3),('NOUN','trouser','dobj',1),('PUNCT','.','punct',1)],1),
        ('Every garment must be black except shoes.',[('DET','every','det',1),('NOUN','garment','nsubj',3),('AUX','must','aux',3),('AUX','be','ROOT',3),('ADJ','black','acomp',3),('ADP','except','prep',3),('NOUN','shoe','pobj',5),('PUNCT','.','punct',3)],3)]:
        doc=parsed(text,rows,root)
        assert reader._query(text,doc,lambda _:pytest.fail('Strict source must not reach NLI')) is None


def test_absolute_style_question_retains_target_without_inventing_requirement():
    text='Is this formal?';doc=parsed(text,[('AUX','be','ROOT',0),('PRON','this','nsubj',0),('ADJ','formal','acomp',0),('PUNCT','?','punct',0)],0)
    prediction=dict(source=text,source_sha256=reader.digest(text),hypotheses_sha256=reader.digest(review_intent_semantics.HYPOTHESES),entailed=['general_appearance'])
    result=reader.interpret(text,'','',parser=lambda _:doc,classifier=lambda _:prediction,compiler=lambda _:pytest.fail('No clothing command'),occasion_reader=lambda _:pytest.fail('No event'))
    assert result['clauses']==[] and result['appearance_targets'][0]['query'] and result['appearance_targets'][0]['direction']=='absolute'
    args=setup(fixture('formal_shirt_trousers'),'style_relationship');args[0]['request']=result
    value=feedback.evaluate(*args)
    assert 'formal appearance you asked about' in value['overall'] and not args[0]['requirements']


def test_existing_hyphenated_category_is_not_silently_changed_to_shirt():
    text='T-shirt and trousers'
    doc=parsed(text,[('NOUN','t','compound',2),('PUNCT','-','punct',2),('NOUN','shirt','ROOT',2),('CCONJ','and','cc',2),('NOUN','trouser','conj',2)],2)
    selectors=reader._selectors(text,doc)
    assert {r['category'] for r in selectors}=={'t_shirt','trousers'}


@pytest.mark.parametrize('case',['B007','B014','B016','B052','B065','B072','B073','B075','B076','B079','B083','C011','C035','C047','C048','C053'])
def test_complete_retained_request_to_assessment_preserves_requirements_and_inventory(case):
    from app.application.outfit_review import review_feedback,request_assessment_candidate
    request=replay(ROWS[case])['actual'];args=setup(fixture('formal_shirt_sporty_shorts'),'general_appearance')
    args[0]['request']=request;catalog=dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category']) for n,g in enumerate(args[1],1)],facts={k:r['value'] for k,r in args[2].items() if r['state']=='confirmed'},references=args[2],confirmation_sha256=reader.digest(args[1]))
    args[0]['requirements']=review_feedback._requirement_results(request,catalog,clause_model=request_assessment_candidate.CompiledReviewClause)
    before=deepcopy(args);result=feedback.evaluate(*args)
    assert args==before and result['scores'] is None
    assert all(row['typed']!={'intent':'outfit_recommendation'} for row in args[0]['requirements'])
    for row in args[0]['requirements']:
        s=row['source'];assert request['sources'][s['field']][s['start']:s['end']]==s['text']
    conflicts=[r for r in args[0]['requirements'] if not r['optional'] and r['truth'] is False]
    if conflicts:assert 'requirement' in result['overall']
    if case in ('B076',):assert result['restriction_bindings'][0]['state']=='unresolved'  # This confirmed outfit has shorts, not trousers.


def test_new_reader_remains_unavailable_to_production_dispatch_and_dto():
    from app.application.outfit_review import review_dispatch
    from app.api.outfit_review_active_routes import ActiveEvaluate
    from tests.test_outfit_review_request_feedback import body
    from pydantic import ValidationError
    assert review_dispatch.selected()=='outfit-review-request-1.1.0'
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)
    value=body();value['review_request_version']=reader.VERSION
    with pytest.raises(ValidationError):ActiveEvaluate.model_validate(value)
