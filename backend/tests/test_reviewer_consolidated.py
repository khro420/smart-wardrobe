"""Deterministic/retained-source controls. Any missing model evidence stays missing."""
from pathlib import Path
from copy import deepcopy
import json
import pytest
from app.application.outfit_review import review_request_consolidated as reader,review_requirement_source as conditions,review_source
from tests.reviewer_hybrid_controls import reconstruct
from tests.test_outfit_review_request_feedback import no_execution
from tests.test_reviewer_comprehensive_feedback import setup,fixture

pytestmark=pytest.mark.usefixtures('no_execution')
ROWS={r['id']:r for r in json.loads((Path(__file__).parent/'fixtures/reviewer_consolidated_exposed.json').read_text())['cases']}


def retained(case,**changes):
    row=ROWS[case];calls=[]
    def parser(raw):
        calls.append(raw)
        record=next((r for r in row['trace'] if r['kind']=='syntax' and r['source']==raw),None)
        if not record:raise ValueError('No retained original syntax')
        return reconstruct(record)
    def lookup(kind,raw):
        record=next((r for r in row['trace'] if r['kind'] in (kind,kind+'_refusal') and r['source']==raw),None)
        if not record or 'value' not in record:raise ValueError('Missing or refused retained '+kind+' for the exact source')
        return deepcopy(record['value'])
    options=dict(parser=parser,compiler=lambda s:lookup('compiler',s),classifier=lambda s:lookup('classifier',s),occasion_reader=lambda s:lookup('activity',s));options.update(changes)
    return reader.interpret(**row['sources'],**options),calls


@pytest.mark.parametrize('case',list(ROWS))
def test_original_source_is_parsed_once_and_span_identity_is_preserved(case):
    value,calls=retained(case)
    assert len(calls)==len([v for v in ROWS[case]['sources'].values() if v.strip()])
    assert reader.validate(value,ROWS[case]['sources'])==value


@pytest.mark.parametrize('case',['A001','A006','A008'])
def test_opinion_and_check_requests_reach_semantics_instead_of_a_strength_or_root_gate(case):
    value,_=retained(case)
    assert value['components'][0]['speech_act']=='review_question'
    assert value['fully_interpreted']
    assert value['retained_evidence_gaps'] and not value['clauses']
    assert value['semantic_evidence'][0]['prediction'] is None
    assert value['semantic_evidence'][0]['source_witness'] is True


def test_epistemic_uncertainty_does_not_create_a_negative_clothing_condition():
    value,_=retained('A003');assert value['components'][0]['speech_act']=='uncertain_statement'
    assert value['clauses']==[]


@pytest.mark.parametrize('case,context,role',[
    ('A025','academic.presentation','presenter'),('A026','academic.presentation','attendee'),('A027','professional.job_interview','candidate'),
    ('A028','professional.job_interview','interviewer'),('A029','review.athletic_activity','participant'),('A030','review.athletic_activity','spectator'),
    ('A031','everyday.shopping','unspecified'),('A032','social.cafe_meetup','unspecified'),('A033','academic.library_study','unspecified'),('A035','professional.office_day','unspecified')])
def test_event_graph_uses_complete_component_and_preserves_participant_role(case,context,role):
    value,_=retained(case)
    assert any(r['interpretation']['context']==context and r['interpretation']['role']==role for r in value['occasions'])
    if case=='A025':assert 'I give my presentation' in value['occasions'][0]['source']['text']


@pytest.mark.parametrize('case',['A049','A050','A051','A052','A053','A054','A055','A056','A057','A058','A059','A062','A064'])
def test_active_passive_optional_and_quantified_conditions_are_precisely_represented(case):
    value,_=retained(case);assert value['fully_interpreted'] and value['clauses']
    for row in value['clauses']:conditions.validate(row['document'])


def groups(value):return [g for c in value['clauses'] for g in (c['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]


def test_exact_categories_same_member_binding_and_palette_vs_primary_are_separate():
    value,_=retained('A052');g=groups(value)[0]
    assert g['role']=='upper'
    assert {p['attribute'] for p in g['conditions']}=={'category','palette_colour','pattern'}
    assert next(p for p in g['conditions'] if p['attribute']=='category')['values']==['shirt']
    primary,_=retained('A064');assert any(p['attribute']=='primary_colour' for g in groups(primary) for p in g['conditions'])


def test_or_and_negation_and_strength_cannot_flatten():
    value,_=retained('A053');assert groups(value)[0]['conditions'][0]['values']==['skirt','trousers']
    none,_=retained('A056');assert groups(none)[0]['quantifier']=='none'
    optional,_=retained('A059');assert groups(optional)[0]['conditions'][0]['values']==['shirt']
    assert optional['clauses'][1]['optional'] and optional['clauses'][1]['document']['hard_intent'] is None


@pytest.mark.parametrize('case',['A060','A061','A078'])
def test_conditions_and_exceptions_remain_targeted_unresolved_not_asserted(case):
    value,_=retained(case);assert not value['fully_interpreted'] and value['clauses']==[]
    assert value['unresolved'][0]['kind']=='conditional' and 'Conditional and exception' in value['unresolved'][0]['reason']


@pytest.mark.parametrize('case,kind',[('A063','requirement_conflict'),('A077','target_conflict'),('A073','attribute_lookup'),('A074','attribute_lookup'),('A079','unsupported_action'),('A080','unsupported')])
def test_targeted_clarification_is_specific_and_original_condition_source_stays(case,kind):
    value,_=retained(case);assert not value['fully_interpreted']
    assert any(r['kind']==kind for r in value['unresolved'])


def test_social_coffee_activity_does_not_require_an_unnecessary_venue_or_invent_cafe():
    value,_=retained('A075')
    assert value['fully_interpreted']
    assert value['occasions'][0]['interpretation']['context']=='review.social_activity'
    assert value['occasions'][0]['interpretation']['dress_code'] is None


@pytest.mark.parametrize('case',['A049','A050','A051','A052','A053','A055','A056','A057','A058','A059','A062','A063','A064'])
def test_request_to_assessment_uses_exact_confirmed_inventory_and_unknown_restraint(case):
    from app.application.outfit_review import review_feedback,review_feedback_v14,request_assessment_candidate
    value,_=retained(case);args=setup(fixture('formal_shirt_sporty_shorts'))
    args[0]['request']=value;before=deepcopy(args[1])
    catalog=dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category']) for n,g in enumerate(args[1],1)],facts={k:r['value'] for k,r in args[2].items() if r['state']=='confirmed'},references=args[2],confirmation_sha256=reader.digest(args[1]))
    args[0]['requirements']=review_feedback._requirement_results(value,catalog,clause_model=request_assessment_candidate.CompiledReviewClause,requirement_reader=conditions)
    result=review_feedback_v14.evaluate(*args)
    assert args[1]==before and result['scores'] is None
    if any(not r['optional'] and r['truth'] is False for r in args[0]['requirements']):assert 'requirement' in result['overall']
    if case=='A050':assert args[0]['requirements'][0]['truth'] is True
    if case=='A057':assert args[0]['requirements'][0]['truth'] is False
    if case=='A064':assert args[0]['requirements'][0]['truth'] is None


def test_confirmation_evidence_cannot_promote_a_generic_top_to_a_shirt():
    value,_=retained('A049');args=setup(fixture('formal_shirt_trousers'))
    from app.application.outfit_review import review_feedback,request_assessment_candidate
    args[1][0]['category']='top';args[2]['item1.category']['value']=['top']
    args[1][0]['colours']['values']=['blue'];args[2]['item1.colours']['value']=['blue']
    catalog=dict(inventory=[dict(alias=f'item{n}',id=g['id'],label=g['category']) for n,g in enumerate(args[1],1)],facts={k:r['value'] for k,r in args[2].items() if r['state']=='confirmed'},references=args[2],confirmation_sha256=reader.digest(args[1]))
    rows=review_feedback._requirement_results(value,catalog,clause_model=request_assessment_candidate.CompiledReviewClause,requirement_reader=conditions)
    assert rows[0]['truth'] is None  # Generic Top does not prove Shirt or its absence.


def test_candidate_does_not_execute_any_historical_reader_or_select_production(monkeypatch):
    from app.application.outfit_review import review_request,review_request_candidate,review_request_v12,review_request_hybrid,review_dispatch
    for module in (review_request,review_request_candidate,review_request_v12,review_request_hybrid):monkeypatch.setattr(module,'interpret',lambda *a,**kw:pytest.fail('Historical interpreter cascade'))
    value,_=retained('A049');assert value['fully_interpreted']
    # This archival isolation test explicitly selects its original dispatch.
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CURRENT)
    assert review_dispatch.selected()=='outfit-review-request-1.1.0'
    with pytest.raises(ValueError):review_dispatch.resolve(reader.VERSION)


@pytest.mark.parametrize('case',['A001','A006','A008'])
def test_source_routing_mechanism_with_an_explicit_semantic_mock(case):
    from app.application.outfit_review import review_intent_semantics
    def predicted(raw):
        return dict(source=raw,source_sha256=reader.digest(raw),hypotheses_sha256=reader.digest(review_intent_semantics.HYPOTHESES),entailed=['general_appearance'],provenance='Synthetic test double; not real model accuracy')
    value,_=retained(case,classifier=predicted)
    assert value['fully_interpreted'] and not value['clauses']
    assert {r['kind'] for r in value['intents']}==({'colour_coordination'} if case=='A008' else {'general_appearance'})


def test_new_source_frames_do_not_promote_permission_or_category_universals():
    from tests.test_outfit_review_request_understanding import parsed
    for text,rows in [
        ('I can wear a blue shirt.',[('PRON','I','nsubj',2),('AUX','can','aux',2),('VERB','wear','ROOT',2),('DET','a','det',5),('ADJ','blue','amod',5),('NOUN','shirt','dobj',2),('PUNCT','.','punct',2)]),
        ('All shirts must be blue.',[('DET','all','det',1),('NOUN','shirt','nsubj',3),('AUX','must','aux',3),('AUX','be','ROOT',3),('ADJ','blue','acomp',3),('PUNCT','.','punct',3)])]:
        doc=parsed(text,rows,2 if text.startswith('I') else 3);document,reason=conditions.compile(text,doc)
        assert document is None and reason


def test_exact_document_and_source_identity_are_validated_after_assembly():
    value,_=retained('A049');value['clauses'][0]['document']['hard_intent']['conditions']['groups'][0]['conditions'][0]['values']=['jersey']
    value['identity_sha256']=reader.digest({k:v for k,v in value.items() if k!='identity_sha256'})
    with pytest.raises(ValueError,match='document changed'):reader.validate(value,ROWS['A049']['sources'])


def test_genuine_other_person_role_does_not_become_the_wearer_role():
    from tests.test_outfit_review_request_understanding import parsed
    text='My friend is the presenter at a presentation.'
    rows=[('PRON','my','poss',1),('NOUN','friend','nsubj',2),('AUX','be','ROOT',2),('DET','the','det',4),('NOUN','presenter','attr',2),('ADP','at','prep',4),('DET','a','det',7),('NOUN','presentation','pobj',5),('PUNCT','.','punct',2)]
    with pytest.raises(ValueError,match='somebody else'):reader._events(text,parsed(text,rows,2),lambda _:pytest.fail('No learned role inference needed'))


@pytest.mark.parametrize('case',['B060','C040'])
def test_question_about_a_requirement_is_not_an_adopted_prohibition(case):
    value,_=retained(case)
    assert not value['fully_interpreted'] and not value['clauses']
    assert value['unresolved'][0]['kind']=='requirement_question'


@pytest.mark.parametrize('case',['B018','C005','C012'])
def test_embedded_activity_cannot_be_lost_in_an_accepted_general_review(case):
    value,_=retained(case)
    # No full-component activity trace was retained. Fragment results cannot
    # be relabelled as evidence for the complete original event component.
    assert not value['fully_interpreted'] and value['occasions']==[]
    assert any('Missing or refused retained activity' in r['reason'] for r in value['unresolved'])


def test_target_conflict_explanation_binds_both_directions():
    value,_=retained('A077')
    row=next(r for r in value['unresolved'] if r['kind']=='target_conflict')
    assert 'more formal' in row['source']['text'] and 'less formal' in row['source']['text']


@pytest.mark.parametrize('case',['A050','A057','A059','A064'])
def test_complete_inactive_build_selects_the_exact_requirement_reader(monkeypatch,case):
    from types import SimpleNamespace
    from app.application.outfit_review import review_feedback_v14
    from app.development.outfit_review_pilot import occasion_view
    request,_=retained(case);_,inventory,refs,data=setup(fixture('formal_shirt_sporty_shorts'))
    data.update(request['sources'],garments=deepcopy(inventory))
    baseline=dict(assessment=dict(inventory=deepcopy(inventory),fixture_references=deepcopy(refs),
        styling_assessment='not_assessable',appearance_comparison=dict(target_style=None,truth=None),e6=dict(relationships=[])),presentation={})
    before=deepcopy(baseline)
    monkeypatch.setattr(occasion_view,'real_feedback',lambda *a:deepcopy(baseline))
    request_reader=SimpleNamespace(interpret=lambda *a:deepcopy(request),validate=reader.validate)
    result=review_feedback_v14.build(None,None,None,data,'f'*64,request_reader=request_reader)
    assert baseline==before and result['version']==review_feedback_v14.VERSION
    assessment=result['review_assessment']
    assert assessment['request']==request and assessment['appearance_evaluation']['scores'] is None
    assert all(r['version']==conditions.VERSION for r in assessment['requirement_projections'])
    if case=='A050':assert assessment['requirements'][0]['truth'] is True
    if case=='A057':assert assessment['requirements'][0]['truth'] is False and 'conflict' in result['presentation']['summary']
    if case=='A059':assert any(r['optional'] for r in assessment['requirements'])
    if case=='A064':assert assessment['requirements'][0]['truth'] is None and 'partial' in result['presentation']['summary'].lower()
