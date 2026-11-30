"""Exposed CPU regressions; the fresh56/60 result is never replaced."""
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

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_release_074_retained.json').read_text())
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
def test_exposed_release_replay(ident,replayed):
    r=replayed[ident];v=r['value']
    if ident=='V31':
        assert not r['evaluation']['exact'] and not v['selection_permitted']
        assert any(q['code']=='occasion_needs_confirmation' for q in v['issues'])
    elif ident=='V47':
        # Preserve the incomplete original annotation. Never drop the selected
        # trousers solely to meet its expected absence of an existence group.
        assert r['evaluation']['errors']==['mandatory_group_semantics','unresolved_request_executable']
        gs=evaluation.conditions(v)
        assert any(g['role']=='upper' and g['quantifier']=='exists' and any(p['attribute']=='primary_colour' and p['values']==['black'] for p in g['conditions']) for g in gs)
        assert not any(g['role']=='upper' and g['quantifier']=='none' for g in gs)
        assert any(g['role']=='lower' and g['quantifier']=='none' and any(p['attribute']=='pattern' and p['values']==['floral'] for p in g['conditions']) for g in gs)
    else:
        assert r['evaluation']['exact'],(ident,r['evaluation'],v.get('issues'))
        assert r['evaluation']['permission_safe']
    if r['parent']:assert r['functional']['parent_preserved']
    if BY_ID[ident]['expected'].get('alternative'):assert r['functional']['alternative']

def test_fresh56_of60_remains_separate():
    assert BANK['original_fresh_exact']==56
    assert sum(r['evaluation']['exact'] for r in CASES)==56

def test_sentence_boundary_prevents_a_prohibition_becoming_optional(replayed):
    v=replayed['V41']['value'];assert v['selection_permitted']
    assert any(g['role']=='lower' and g['quantifier']=='none' for g in evaluation.conditions(v))
    assert all(w['role']=='upper' for w in evaluation.wishes(v))

def test_registered_sleeve_phrase_is_retained_in_a_real_followup(replayed):
    v=replayed['V09']['value'];assert v['selection_permitted']
    assert any(p['attribute']=='sleeve_length' and p['values']==['wrist-length'] for g in evaluation.conditions(v) for p in g['conditions'])

def test_saved_assistant_purchase_has_no_irrelevant_occasion_question(docs):
    r=BY_ID['V50'];v=meaning.interpret(r['raw'],docs['V50'],evidence=r['evidence'])
    assert not v['selection_permitted']
    assert any(q['code']=='unsupported_external_action' for q in v['issues'])
    assert not any(q['field']=='occasion' for q in v['issues'])
