"""Retained real NLI evidence: exposed regressions, never fresh accuracy."""
from copy import deepcopy
from pathlib import Path
import json
from functools import lru_cache
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.development.recommender_language import modelled_candidate as frozen,verified_candidate as corrected,verified_semantics,semantic_intent
from app.development.recommender_language.issues import ImplementationLimit,GenuineAmbiguity
from app.development.mixed_wardrobe import semantic_model,core
from tests.test_fashion_compatibility_v2 import frozen as wardrobe,scope
from app.development.recommender_language import soft_selection
from app.development.recommender_language import verified_turn,turn_execution
from tests.recommender_quality_replay import BANK as PARENTS,annotations
from app.application.nlp.compositional_input_v1 import normalize
from app.development.recommender_language import next_candidate
from app.domain.value_objects.attribute_conditions import AttributeRequestError

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_semantic_authority_retained.json').read_text())

@lru_cache(None)
def docs():
    out={};vocab=English().vocab
    for row in BANK['cases']:
        ts=row['tokens'];out[row['id']]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return out

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*args):raise AssertionError('One authorized batch completed; no further inference')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)

def row(ident):return next(r for r in BANK['cases'] if r['id']==ident)
def read(ident,reader=corrected):
    r=row(ident);return reader.interpret(r['raw'],docs()[ident],evidence=r['model_evidence'])

def test_original_false_acceptance_is_preserved_and_corrected_separately():
    assert read('M47',frozen)['request']['context']['situation']['values']==['ceremony.wedding']
    assert row('M47')['original_candidate_evaluation']==['false_acceptance']
    with pytest.raises(ImplementationLimit,match='non_guest'):read('M47')

@pytest.mark.parametrize('ident,role',[('M01','guest'),('M04','candidate'),('M05','interviewer')])
def test_explicit_source_roles_do_not_depend_on_incorrect_nli_role_scores(ident,role):
    result=read(ident);r=result['model_context_resolution']
    assert result['request']['context']['role']['values']==[role]
    assert r['role_authority']=='source_grammar'
    assert r['evidence']==row(ident)['model_evidence']
    assert r['role_spans']

@pytest.mark.parametrize('ident',['M02','M03','M10','M11','M12','M13','M14','M15','M16','M17','M18'])
def test_source_unit_nli_supplies_meaningful_context_without_event_keyword_gate(ident):
    r=read(ident)
    assert r['request']['context']['situation']['values']==[row(ident)['expected']['context']]

def test_unclear_model_role_is_an_implementation_limit_not_claimed_user_ambiguity():
    with pytest.raises(ImplementationLimit,match='role_understanding'):read('M06')

@pytest.mark.parametrize('ident',['M09','M19'])
def test_absolute_model_support_is_not_lowered_after_observing_false_refusals(ident):
    with pytest.raises(ImplementationLimit,match='context_not_established'):read(ident)

def test_unrelated_participants_do_not_acquire_wearer_role():
    with pytest.raises(GenuineAmbiguity):read('M41')

@pytest.mark.parametrize('ident',[f'M{i:02d}' for i in range(39,49)])
def test_all_frozen_refusal_controls_stay_rejected_by_corrected_source_verifier(ident):
    with pytest.raises(AttributeRequestError):read(ident)

@pytest.mark.parametrize('ident',['M21','M22','M23','M27','M28','M30','M33','M34','M35','M37'])
def test_interpretation_executes_with_original_hard_kernel_and_independent_soft_evidence(monkeypatch,ident):
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:wardrobe())
    d=read(ident)
    first=soft_selection.select(scope(),d,'wearer',d['soft_wishes'])
    second=soft_selection.select(scope(),d,'wearer',d['soft_wishes'],independent=True)
    assert first==second
    assert first['publication']=='withheld'

def test_model_source_and_negative_operator_tampering_cannot_pass_source_binding():
    r=row('M33');bad=deepcopy(r['model_evidence']);bad['plan_sha256']='0'*64
    with pytest.raises(ValueError):corrected.interpret(r['raw'],docs()['M33'],evidence=bad)

def test_possession_is_bound_to_the_event_nominal_not_another_person():
    # Authored grammatical controls, not additional real parser outputs.
    own=Doc(English().vocab,words=['our','wedding','ceremony'],heads=[2,2,2],deps=['poss','compound','ROOT'],pos=['PRON','NOUN','NOUN'],lemmas=['our','wedding','ceremony'])
    other=Doc(English().vocab,words=['my','sister',"'s",'wedding'],heads=[1,3,1,3],deps=['poss','poss','case','ROOT'],pos=['PRON','NOUN','PART','NOUN'],lemmas=['my','sister',"'s",'wedding'])
    assert verified_semantics.own_wedding(own)
    assert not verified_semantics.own_wedding(other)

def parent(ident):
    r=next(r for r in PARENTS['cases'] if r['id']==ident)
    return next_candidate.interpret(r['raw'],annotations()[normalize(r['raw'])['normalized_text']])

@pytest.mark.parametrize('ident',[f'M{i:02d}' for i in range(49,59)]+['M60'])
def test_real_followup_execution_separates_implementation_failures_from_ambiguity(monkeypatch,ident):
    r=row(ident);monkeypatch.setattr(core,'rows_from_catalog',lambda *_:wardrobe())
    root=turn_execution.start(scope(),parent(r['expected']['parent']),'wearer',parent_id='p')
    initial=deepcopy(root['state'])
    def run(independent=False):return verified_turn.turn(scope(),root['state'],r['raw'],docs()[ident],owner='owner',wearer='wearer',parent_id='p',evidence=r['model_evidence'],independent=independent)
    if ident=='M54':
        with pytest.raises(GenuineAmbiguity):run()
    else:
        first=run();second=run(True)
        assert first['operation']==r['expected']['operation'] and first['result']==second['result']
        assert first['publication']=='withheld'
        if ident=='M60':assert len(first['state']['document']['soft_wishes'])>=2
    assert root['state']==initial

def test_uncertain_occasion_change_preserves_parent_and_reports_model_limit(monkeypatch):
    r=row('M59');monkeypatch.setattr(core,'rows_from_catalog',lambda *_:wardrobe())
    root=turn_execution.start(scope(),parent(r['expected']['parent']),'wearer',parent_id='p');initial=deepcopy(root['state'])
    with pytest.raises(ImplementationLimit,match='context_not_established'):
        verified_turn.turn(scope(),root['state'],r['raw'],docs()['M59'],owner='owner',wearer='wearer',parent_id='p',evidence=r['model_evidence'])
    assert root['state']==initial

def test_an_alternative_cannot_discard_a_new_condition(monkeypatch):
    old=docs()['M49'];words=[t.text for t in old][:-1]+['without','shorts','.'];n=len(old)-1
    d=Doc(English().vocab,words=words,heads=[t.head.i for t in old][:-1]+[1,n,1],deps=[t.dep_ for t in old][:-1]+['prep','pobj','punct'],pos=[t.pos_ for t in old][:-1]+['ADP','NOUN','PUNCT'],lemmas=[t.lemma_ for t in old][:-1]+['without','shorts','.'])
    with pytest.raises(ImplementationLimit):verified_turn.alternative(d.text,d)
