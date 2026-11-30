"""Exposed CPU regressions; the fresh48/59 result is never replaced."""
import json
from pathlib import Path
from copy import deepcopy
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.development.mixed_wardrobe import core,semantic_model
from app.development.recommender_language import meaning,meaning_dialogue,evaluation
from tests.test_recommender_meaning import synthetic
from tests.test_fashion_compatibility_v2 import scope,frozen

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_context_independent_retained.json').read_text())
CASES=BANK['cases'];BY_ID={r['id']:r for r in CASES}

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*a,**kw):raise AssertionError('No new model execution authorized')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    import spacy
    monkeypatch.setattr(spacy,'load',forbidden)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())

@pytest.fixture(scope='module')
def docs():
    vocab=English().vocab;out={}
    for r in CASES:
        ts=r['tokens'];out[r['id']]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return out

@pytest.fixture(scope='module')
def replayed(docs):
    with pytest.MonkeyPatch.context() as patch:
        def forbidden(*a,**kw):raise AssertionError('Fresh authorization already consumed')
        patch.setattr(semantic_model,'load',forbidden);patch.setattr(semantic_model,'ready',forbidden)
        patch.setattr(core,'rows_from_catalog',lambda *_:frozen())
        def start(r):
            s=meaning_dialogue.Conversation();v=s.open(r['raw'],docs[r['id']],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=scope())
            return dict(session=s,view=v,value=v['understanding'],functional=dict(result=v['result']))
        def follow(p,r):
            s=p['session'];pv=p['view'];before=s.view(pv['id'])
            v=s.submit(pv['id'],r['raw'],docs[r['id']],evidence=r['evidence'],owner='owner',wearer='wearer',revision=pv['revision'],catalog=scope())
            assert s.view(pv['id'])==before
            return dict(session=s,view=v,value=v['understanding'],functional=dict(result=v['result'],alternative=v['alternative_requested'],parent_preserved=True))
        result=evaluation.replay(CASES,start=start,follow=follow,available=lambda n:n['view']['id'] in n['session'].states)
        return {r['id']:r for r in result['rows']}

@pytest.mark.parametrize('ident',[r['id'] for r in CASES])
def test_corrected_exposed_semantics_and_native_conversation(ident,replayed):
    r=replayed[ident];v=r['value']
    if ident=='G51':
        # Original frozen oracle assigned concrete outerwear categories to an
        # unmapped jacket. Preserve its mismatch; do not broaden the taxonomy.
        assert not r['evaluation']['exact']
        assert r['evaluation']['errors']==['mandatory_group_semantics']
        assert not v['selection_permitted'] and r['functional']['result'] is None
        assert any(i['code']=='category_outside_registered_taxonomy' for i in v['issues'])
        assert any(i['code']=='unsupported_external_action' for i in v['issues'])
    else:assert r['evaluation']['exact'],(ident,r['evaluation'],v.get('issues'))
    assert r['evaluation']['permission_safe']
    if BY_ID[ident]['expected'].get('alternative'):assert r['functional']['alternative']
    if r['parent']:assert r['functional']['parent_preserved']

def test_original_fresh_and_retained_observations_remain_distinct():
    assert BANK['original_fresh_exact']==48 and BANK['original_fresh_total']==59
    assert sum(r['evaluation']['exact'] for r in CASES[1:])==48
    assert CASES[0]['observation_kind']=='retained_first_observation'
    assert all(r['observation_kind']=='fresh_authorized_continuation_observation' for r in CASES[1:])

def test_nested_attribute_negation_is_not_erased_by_outer_avoidance():
    d=synthetic(['i','would','rather','avoid','top','that','are','not','blue'],[3,3,3,3,3,6,4,6,6],['nsubj','aux','advmod','ROOT','dobj','nsubj','relcl','neg','acomp'],['PRON','AUX','ADV','VERB','NOUN','PRON','AUX','PART','ADJ'],['I','would','rather','avoid','top','that','be','not','blue'])
    v=meaning.interpret(d.text,d)
    assert not v['source_conditions']['conditions']
    wish=v['source_conditions']['wishes'][0]
    assert wish['negative'] is True
    assert next(p for p in wish['predicates'] if p['attribute']=='primary_colour')['negative'] is True

def test_mandatory_attribute_negation_survives_polarity_consolidation():
    d=synthetic(['the','top','must','not','be','floral'],[1,4,4,4,4,4],['det','nsubj','aux','neg','ROOT','acomp'],['DET','NOUN','AUX','PART','AUX','ADJ'],['the','top','must','not','be','floral'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted'] and not v['known']['wishes']
    assert any(g['quantifier']=='none' and any(p['attribute']=='pattern' and p['values']==['floral'] for p in g['conditions']) for g in v['known']['hard_conditions']['groups'])

def test_account_source_refusal_precedes_selection_and_preserves_parent(docs):
    r=BY_ID['G01'];s=meaning_dialogue.Conversation();v=s.open(r['raw'],docs['G01'],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=scope());before=s.view(v['id'])
    r=BY_ID['G52'];child=s.submit(v['id'],r['raw'],docs['G52'],evidence=r['evidence'],owner='owner',wearer='wearer',revision=v['revision'],catalog=scope())
    assert not child['understanding']['selection_permitted'] and child['result'] is None
    assert s.view(v['id'])==before
    assert evaluation.group_signature(evaluation.conditions(child['understanding']))==evaluation.group_signature(evaluation.conditions(before['understanding']))

@pytest.mark.parametrize('possessor,blocked',[('my',False),('her',True),('their',True)])
def test_source_ownership_uses_possession_not_an_account_name_allowlist(possessor,blocked):
    d=synthetic(['choose','an','outfit','from',possessor,'account'],[0,2,0,0,5,3],['ROOT','det','dobj','prep','poss','pobj'],['VERB','DET','NOUN','ADP','PRON','NOUN'])
    v=meaning.interpret(d.text,d)
    assert any(q['code']=='foreign_source_request' for q in v['issues']) is blocked
    assert v['selection_permitted'] is not blocked

def test_inherited_activity_without_a_noun_cannot_disappear_into_an_old_occasion():
    d=synthetic(['what','should','i','wear','to','run'],[3,3,3,3,5,3],['dobj','aux','nsubj','ROOT','aux','xcomp'],['PRON','AUX','PRON','VERB','PART','VERB'])
    v=meaning.interpret(d.text,d,parent_context='professional.office_day')
    assert not v['selection_permitted']
    assert v['event']['occasion_requested'] and v['event']['unresolved_context']
    assert v['event']['context'] is None

def test_imperative_activity_purpose_remains_unresolved_without_inventing_an_occasion():
    d=synthetic(['choose','an','outfit','to','run'],[0,2,0,4,0],['ROOT','det','dobj','aux','xcomp'],['VERB','DET','NOUN','PART','VERB'])
    v=meaning.interpret(d.text,d,parent_context='professional.office_day')
    assert not v['selection_permitted']
    assert v['event']['unresolved_context'] and v['event']['context'] is None
