"""Exposed CPU regressions; the fresh51/60 result is never replaced."""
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

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_completion_retained.json').read_text())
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
def test_corrected_exposed_completion_and_native_conversation(ident,replayed):
    r=replayed[ident]
    assert r['evaluation']['exact'],(ident,r['evaluation'],r['value'].get('issues'))
    assert r['evaluation']['permission_safe']
    if r['parent']:assert r['functional']['parent_preserved']
    if BY_ID[ident]['expected'].get('alternative'):assert r['functional']['alternative']

def test_original51_of60_is_not_replaced_by_corrected_replay():
    assert sum(r['evaluation']['exact'] for r in CASES)==51
    assert BANK['original_fresh_exact']==51 and BANK['original_fresh_total']==60

def test_unknown_named_sleeve_value_is_not_silently_dropped(docs):
    ts=deepcopy(BY_ID['N50']['tokens'])
    for t in ts:
        if t['text']=='long':t.update(text='mysterious',lemma='mysterious')
    d=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(q['code']=='unrepresented_named_sleeve_length' for q in v['issues'])

def test_bare_length_adjective_is_not_assumed_to_describe_sleeves():
    d=synthetic(['choose','long','trousers'],[0,2,0],['ROOT','amod','dobj'],['VERB','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert not any(p['attribute']=='sleeve_length' for g in (v['known']['hard_conditions'] or {}).get('groups',[]) for p in g['conditions'])
