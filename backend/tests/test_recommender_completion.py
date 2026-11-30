"""Bounded unsupported-action regressions, no pretrained model execution."""
import pytest
from app.development.recommender_language import meaning
from app.development.mixed_wardrobe import semantic_model
from tests.test_recommender_meaning import synthetic
from tests.test_recommender_context_independent_retained import BY_ID
from spacy.lang.en import English
from spacy.tokens import Doc

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*a,**kw):raise AssertionError('No fresh model execution in unit tests')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)

def test_retained_purchase_refusal_does_not_ask_an_occasion_for_payment():
    r=BY_ID['G51'];ts=r['tokens'];d=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    v=meaning.interpret(r['raw'],d,evidence=r['evidence'])
    assert not v['selection_permitted']
    assert any(q['code']=='unsupported_external_action' for q in v['issues'])
    assert not any(q['field']=='occasion' for q in v['issues'])

def test_purchase_prohibition_is_not_a_new_purchase_or_clothing_request():
    d=synthetic(['do','not','purchase','a','blue','top','but','choose','a','white','shirt'],[2,2,2,5,5,2,2,2,10,10,7],['aux','neg','ROOT','det','amod','dobj','cc','conj','det','amod','dobj'],['AUX','PART','VERB','DET','ADJ','NOUN','CCONJ','VERB','DET','ADJ','NOUN'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    conditions=[p for g in v['known']['hard_conditions']['groups'] for p in g['conditions']]
    assert not any('blue' in p['values'] for p in conditions)
    assert any(p['attribute']=='primary_colour' and p['values']==['white'] for p in conditions)

def test_external_action_prohibition_alone_does_not_execute_selection():
    d=synthetic(['do','not','purchase','anything'],[2,2,2,2],['aux','neg','ROOT','dobj'],['AUX','PART','VERB','PRON'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(q['code']=='outside_recommendation_scope' for q in v['issues'])

def test_mandatory_relative_attribute_does_not_become_an_optional_preference():
    d=synthetic(['i','prefer','a','classic','shirt','that','must','be','white'],[1,1,4,4,1,7,7,4,7],['nsubj','ROOT','det','amod','dobj','nsubj','aux','relcl','acomp'],['PRON','VERB','DET','ADJ','NOUN','PRON','AUX','AUX','ADJ'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted']
    assert any(p['attribute']=='primary_colour' and p['values']==['white'] for g in (v['known']['hard_conditions'] or {}).get('groups',[]) for p in g['conditions'])
    assert any(p['attribute']=='style' and p['values']==['classic'] for w in v['known']['wishes'] for p in w['predicates'])
    assert not any(p['attribute']=='primary_colour' for w in v['known']['wishes'] for p in w['predicates'])

@pytest.mark.parametrize('action',['order','pay','book'])
def test_affirmative_external_actions_are_still_refused(action):
    d=synthetic([action,'for','it'],[0,0,1],['ROOT','prep','pobj'],['VERB','ADP','PRON'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(q['code']=='unsupported_external_action' for q in v['issues'])
    assert not any(q['field']=='occasion' for q in v['issues'])
