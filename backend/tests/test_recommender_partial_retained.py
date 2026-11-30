"""Exposed post-batch regressions, never fresh generalization evidence."""
import json
from copy import deepcopy
from pathlib import Path
from functools import lru_cache
import pytest
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.recommender_language import partial,semantic_intent,turn_execution
from app.development.mixed_wardrobe import semantic_model,core
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.test_recommender_semantic_authority_replay import parent
from tests.test_fashion_compatibility_v2 import frozen,scope
from tests.test_recommender_model_assisted import fabricated
from tests.test_recommender_partial import answer_doc

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_partial_retained.json').read_text(encoding='utf-8'))
def row(ident):return next(r for r in BANK['cases'] if r['id']==ident)
@lru_cache(None)
def docs():
    vocab=English().vocab;out={}
    for r in BANK['cases']:
        ts=r['tokens'];out[r['id']]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return out
@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('The single fresh batch has been consumed')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())

def value(ident):
    r=row(ident);return partial.understand(r['raw'],docs()[ident],evidence=r['model_evidence'])

def assert_meaning(v,expected):
    assert v['status']==expected['status'],v['issues']
    context=v['known']['context'] or {}
    if expected.get('context'):assert context['situation']==expected['context']
    if expected.get('role'):assert context['role']==expected['role']
    if expected.get('pending_field'):assert v['issues'][0]['field']==expected['pending_field'] and not v['selection_permitted']
    d=v['document'];groups=(d.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if d else (v['known']['hard_conditions'] or {}).get('groups',[])
    for p in ([expected['predicate']] if expected.get('predicate') else [])+expected.get('predicates',[]):
        assert any(g['role']==p['role'] and (g['quantifier']=='none')==p['negative'] and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) for c in g['conditions']) for g in groups)
    for p in expected.get('wishes',[]):
        assert any(w['role']==p['role'] and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) and c.get('negative',False)==p['negative'] for c in w['predicates']) for w in d['soft_wishes'])
        assert not any(g['quantifier']!='none' and any(c['attribute']==p['attribute'] and set(c['values'])==set(p['values']) for c in g['conditions']) for g in groups)

@pytest.mark.parametrize('ident',[f'P{i:02d}' for i in range(1,45)])
def test_frozen_meaning_and_controls(ident):
    r=row(ident);v=value(ident);before=deepcopy(r['model_evidence'])
    if r['expected']['status']=='blocked':assert not v['selection_permitted'];return
    assert_meaning(v,r['expected']);assert r['model_evidence']==before
    if v['selection_permitted']:
        d=v['document'];a=partial.soft_selection.select(scope(),d,'wearer',d['soft_wishes'])
        assert a==partial.soft_selection.select(scope(),d,'wearer',d['soft_wishes'],independent=True)

@pytest.mark.parametrize('ident',[f'P{i:02d}' for i in range(45,49)])
def test_role_answers_preserve_original_conditions_and_select(ident):
    r=row(ident);p=row(r['expected']['fresh_parent']);sessions=partial.Conversation()
    opened=sessions.open(p['raw'],docs()[p['id']],evidence=p['model_evidence'],owner='owner',wearer='wearer',catalog=scope())
    with pytest.raises(AttributeRequestError):sessions.execute(opened['id'],owner='owner',wearer='wearer',revision=opened['revision'],catalog=scope())
    answered=sessions.answer(opened['id'],r['raw'],docs()[ident],evidence=r['model_evidence'],owner='owner',wearer='wearer',revision=opened['revision'],catalog=scope())
    v=answered['understanding'];assert_meaning(v,r['expected'])
    assert v['known']['hard_conditions']==opened['understanding']['known']['hard_conditions']
    assert v['document']['role_clarification']['source']['raw']==r['raw']
    assert sessions.execute(answered['id'],owner='owner',wearer='wearer',revision=answered['revision'],catalog=scope())==sessions.execute(answered['id'],owner='owner',wearer='wearer',revision=answered['revision'],catalog=scope(),independent=True)

@pytest.mark.parametrize('ident',[f'P{i:02d}' for i in range(49,61)])
def test_executable_refinement_with_parent_preservation(ident):
    r=row(ident);expect=r['expected'];start=turn_execution.start(scope(),parent(expect['retained_parent']),'wearer',parent_id='p');before=deepcopy(start['state'])
    def run(independent=False):return partial.refine(scope(),start['state'],r['raw'],docs()[ident],owner='owner',wearer='wearer',parent_id='p',evidence=r['model_evidence'],independent=independent)
    if expect['operation']=='clarify_reference':
        with pytest.raises(partial.GenuineAmbiguity):run()
    else:
        out=run();assert out['operation']==expect['operation'];assert out['result']==run(True)['result']
        if ident=='P56':
            # Adding blue does not silently revoke the parent's colour condition.
            assert not out['state']['document'].get('revoked_conditions')
        if ident=='P60':assert len(out['state']['document']['soft_wishes'])>=2
        if ident=='P59':
            changed=out['state']['document'];source=changed['context_change']['source_document']
            assert source['normalization']['original_text']==r['raw']
            assert changed['model_context_resolution']==source['model_context_resolution']
            turn_execution.verify(out['state'],scope(),'owner','wearer',out['state']['parent_id'])
    assert start['state']==before

@pytest.mark.parametrize('ident',['P08','P09','P12','P19','P22'])
def test_grammar_authority_does_not_claim_nli_confidence_or_alter_real_scores(ident):
    r=row(ident);v=value(ident)
    assert v['known']['context']['authority']=='existing_source_grammar'
    assert v['known']['context']['model_evidence']==r['model_evidence']
    assert semantic_intent.MIN_ENTAILMENT==.55 and semantic_intent.MIN_MARGIN==.08

@pytest.mark.parametrize('pronoun',['she','he'])
def test_weak_semantic_context_cannot_admit_another_person(pronoun):
    original=docs()['P09'];ts=list(original)
    d=Doc(English().vocab,words=[pronoun if i==0 else t.text for i,t in enumerate(ts)],spaces=[bool(t.whitespace_) for t in ts],heads=[t.head.i for t in ts],deps=[t.dep_ for t in ts],pos=[t.pos_ for t in ts],lemmas=[pronoun if i==0 else t.lemma_ for i,t in enumerate(ts)])
    ev=fabricated(partial.prepare(d.text,d),'academic.library_study')
    for k in semantic_intent.CONTEXTS:ev['probabilities'][k]=[.1,.2,.7]
    v=partial.understand(d.text,d,evidence=ev)
    assert not v['selection_permitted'] and v['issues'][0]['kind']=='genuine_ambiguity'

def test_conflicting_explicit_answer_role_cannot_be_overridden_by_model():
    d=answer_doc();ev=fabricated(partial.prepare(d.text,d),'professional.job_interview','candidate')
    with pytest.raises(partial.GenuineAmbiguity):partial.answer_role(d.text,d,['candidate','interviewer'],ev)

def test_original_fresh_result_is_preserved():
    assert sum(not r['original_fresh_evaluation'] for r in BANK['cases'])==50
    assert len(BANK['cases'])==60

def test_missing_material_evidence_cannot_become_best_available_compliance():
    v=value('P28');d=v['document']
    out=partial.soft_selection.select(scope(),d,'wearer',d['soft_wishes'])
    assert out['hard_status']=='InsufficientEvidence' and out['selection']['selected'] is None

def test_contradiction_is_not_described_as_an_implementation_limit():
    v=value('P42');assert v['issues'][0]['kind']=='contradictory_requirements'

def test_two_explicit_occasions_cannot_be_silently_reduced_to_model_favourite():
    # Authored grammar, not another NLP/model validation request.
    d=Doc(English().vocab,words=['i','need','clothes','for','a','wedding','and','a','job','interview','.'],spaces=[True]*9+[False,False],heads=[1,1,1,2,5,3,5,9,9,5,1],deps=['nsubj','ROOT','dobj','prep','det','pobj','cc','det','compound','conj','punct'],pos=['PRON','VERB','NOUN','ADP','DET','NOUN','CCONJ','DET','NOUN','NOUN','PUNCT'],lemmas=['i','need','clothes','for','a','wedding','and','a','job','interview','.'])
    ev=fabricated(partial.prepare(d.text,d),'ceremony.wedding','guest')
    v=partial.understand(d.text,d,evidence=ev)
    assert not v['selection_permitted']
    assert v['issues'][0]['kind']=='implementation_limit'
    assert set(v['issues'][0]['context_alternatives'])=={'ceremony.wedding','professional.job_interview'}

def test_source_and_model_context_disagreement_is_not_reported_as_user_ambiguity():
    r=row('P09');d=docs()['P09'];ev=fabricated(partial.prepare(r['raw'],d),'social.meal')
    v=partial.understand(r['raw'],d,evidence=ev)
    assert not v['selection_permitted'] and v['issues'][0]['code']=='context_interpretations_disagree'
    assert v['issues'][0]['kind']=='implementation_limit'
