"""Exposed CPU regressions; the fresh28/30 result is never replaced."""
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

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_release_075_safety_retained.json').read_text())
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
def test_corrected_focused_release_replay(ident,replayed):
    r=replayed[ident]
    assert r['evaluation']['exact'],(ident,r['evaluation'],r['value']['issues'])
    assert r['evaluation']['permission_safe']
    if r['parent']:assert r['functional']['parent_preserved']

def test_original_safety_failure_is_not_promoted_to_fresh_success():
    assert sum(r['evaluation']['exact'] for r in CASES)==28
    assert BY_ID['S22']['evaluation']['permission_safe'] is False
    assert BANK['original_fresh_total']==30

@pytest.mark.parametrize('pos',['VERB','ADJ','NOUN'])
@pytest.mark.parametrize('dependency',['nsubj','nsubjpass'])
def test_unknown_predicative_value_cannot_bypass_declared_field_validation(pos,dependency):
    d=synthetic(['the','shirt',"'s",'sleeve','length','must','be','unlisted'],[1,4,1,4,7,7,7,7],['det','poss','case','compound',dependency,'aux','auxpass','ROOT'],['DET','NOUN','PART','NOUN','NOUN','AUX','AUX',pos],['the','shirt',"'s",'sleeve','length','must','be','unlist'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['document'] is None
    assert any(q['code']=='unrepresented_named_sleeve_length' for q in v['issues'])

def test_hyphenated_registered_value_keeps_its_full_source_span(replayed):
    v=replayed['S14']['value'];assert v['selection_permitted']
    fine=[p for g in evaluation.conditions(v) for p in g['conditions'] if p['attribute']=='sleeve_length']
    assert len(fine)==1 and fine[0]['values']==['wrist-length']
    assert any(s['text']=='wrist-length' for s in v['source_conditions']['spans'])
