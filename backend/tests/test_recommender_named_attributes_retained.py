"""Exposed CPU regressions; the fresh13/20 end-to-end result is never replaced."""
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

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_named_attributes_retained.json').read_text())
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
def test_named_field_retained_workflow(ident,replayed):
    r=replayed[ident]
    assert r['evaluation']['permission_safe']
    # The frozen ready expectation for F07 is finally executable through the
    # shared typed contract; the original failed fresh result is unchanged.
    assert r['evaluation']['exact'],(ident,r['evaluation'],r['value']['issues'])
    if r['parent']:assert r['functional']['parent_preserved']

def test_original_fresh_failures_and_expected_capability_are_preserved():
    assert sum(r['evaluation']['exact'] for r in CASES)==13
    assert not BY_ID['F17']['evaluation']['permission_safe']
    assert not BY_ID['F18']['evaluation']['permission_safe']
    assert BY_ID['F07']['expected']['status']=='ready'
