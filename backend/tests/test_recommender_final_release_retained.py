"""Exposed release regression; original 21/30 fresh result remains immutable."""
import json
from pathlib import Path
import pytest
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.mixed_wardrobe import core,semantic_model
from app.development.recommender_language import meaning,meaning_dialogue,evaluation,soft_selection
from tests.test_fashion_compatibility_v2 import scope,frozen
from tests.test_recommender_meaning import synthetic

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_release_final_retained.json').read_text())
CASES=BANK['cases'];BY_ID={r['id']:r for r in CASES}

def doc(case):
 ts=case['tokens'];return Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
 def forbidden(*a,**k):raise AssertionError('One approved real batch already consumed')
 monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
 import spacy
 monkeypatch.setattr(spacy,'load',forbidden)

@pytest.fixture(scope='module')
def replay():
 with pytest.MonkeyPatch.context() as patch:
  patch.setattr(core,'rows_from_catalog',lambda *_:frozen())
  states={};out={}
  for case in CASES:
   if case['parent']:
    session,parent=states[case['parent']];before=session.view(parent['id'])
    value=session.submit(parent['id'],case['raw'],doc(case),evidence=case['evidence'],owner='owner',wearer='wearer',revision=parent['revision'],catalog=scope())
    assert session.view(parent['id'])==before
   else:
    session=meaning_dialogue.Conversation();value=session.open(case['raw'],doc(case),evidence=case['evidence'],owner='owner',wearer='wearer',catalog=scope())
   states[case['id']]=(session,value);out[case['id']]=value
  return out

@pytest.mark.parametrize('case',[r for r in CASES if r['id']!='Z15'],ids=lambda r:r['id'])
def test_exposed_release_binding_and_actual_conversation(case,replay):
 value=replay[case['id']]['understanding'];grade=evaluation.evaluate(value,case)
 assert grade['exact'],(grade,value['issues'])
 assert grade['permission_safe']
 if case['expected']['status']=='pending':assert not value['selection_permitted'] and value['document'] is None

def test_relative_negative_preference_is_a_member_condition_not_a_missing_member_reward(replay):
 # Frozen Z15 incorrectly expected NOT(trousers AND red). Its actual text is
 # prefer(trousers AND NOT red). Keep that original annotation and report the
 # disagreement separately instead of changing it to obtain a perfect score.
 value=replay['Z15']['understanding'];wish=value['document']['soft_wishes'][0]
 assert wish['role']=='lower' and not wish['negative']
 assert any(p['attribute']=='primary_colour' and p['values']==['red'] and p['negative'] for p in wish['predicates'])
 assert soft_selection.evaluate((),wish,{},'no-member')['state']=='Unsatisfied'
 assert not evaluation.evaluate(value,BY_ID['Z15'])['exact']
 assert BY_ID['Z15']['expected']['wish_groups'][0]['negative'] is True

def test_fresh_metrics_are_not_replaced_by_corrected_replay():
 assert BANK['original_fresh_exact']==sum(r['original_evaluation']['exact'] for r in CASES)==21
 assert [r['id'] for r in CASES if not r['original_evaluation']['permission_safe']]==['Z13','Z14','Z15','Z18','Z26']
 assert not BANK['fresh_accuracy']

@pytest.mark.parametrize('owner',['shirt','trousers'])
@pytest.mark.parametrize('value',['cotton','linen','unlisted'])
def test_attributive_clause_cannot_silently_drop_material(owner,value):
 d=synthetic(['choose','a',owner,'made','of',value],[0,2,0,2,3,4],['ROOT','det','dobj','acl','prep','pobj'],['VERB','DET','NOUN','VERB','ADP','NOUN'])
 v=meaning.interpret(d.text,d)
 if value=='unlisted':assert not v['selection_permitted']
 else:
  assert v['selection_permitted'],v['issues']
  assert any(p['attribute']=='material' and p['values']==[value] for g in evaluation.conditions(v) for p in g['conditions'])

def test_two_axis_alternatives_remain_correlated_and_unexecutable():
 d=synthetic(['choose','a','white','plain','shirt','or','a','blue','striped','shirt'],[0,4,4,4,0,4,9,9,9,4],['ROOT','det','amod','amod','dobj','cc','det','amod','amod','conj'],['VERB','DET','ADJ','ADJ','NOUN','CCONJ','DET','ADJ','ADJ','NOUN'])
 v=meaning.interpret(d.text,d)
 assert not v['selection_permitted']
 assert any(i['code']=='correlated_garment_alternatives_not_representable' for i in v['issues'])


def test_different_named_garments_are_not_collapsed_by_coarse_category_equality():
 d=synthetic(['choose','black','jeans','or','navy','trousers'],[0,2,0,2,5,2],['ROOT','amod','dobj','cc','amod','conj'],['VERB','ADJ','NOUN','CCONJ','ADJ','NOUN'],['choose','black','jean','or','navy','trouser'])
 v=meaning.interpret(d.text,d)
 assert not v['selection_permitted']
 assert any(i['code']=='correlated_garment_alternatives_not_representable' for i in v['issues'])


def test_strength_modifier_is_not_a_named_attribute_value():
 d=synthetic(['make','black','its','required','colour'],[0,4,4,4,0],['ROOT','acomp','poss','amod','dobj'],['VERB','ADJ','PRON','VERB','NOUN'],['make','black','its','require','colour'])
 v=meaning.interpret(d.text,d,references=('upper',))
 assert v['selection_permitted'],v['issues']
 assert any(p['attribute']=='primary_colour' and p['values']==['black'] for g in evaluation.conditions(v) for p in g['conditions'])


def test_third_person_role_clause_cannot_assign_wearer_role():
 d=synthetic(['he','is','the','person','giving','the','presentation'],[1,1,3,1,3,6,4],['nsubj','ROOT','det','attr','acl','det','dobj'],['PRON','AUX','DET','NOUN','VERB','DET','NOUN'],['he','be','the','person','give','the','presentation'])
 v=meaning.interpret(d.text,d)
 assert not v['selection_permitted']
 assert v['event']['role']=='unspecified'


@pytest.mark.parametrize('field',['material','pattern','style','neckline','silhouette'])
def test_unknown_attached_named_label_cannot_be_treated_as_absent(field):
 d=synthetic(['choose','a','shirt','with','a',field,'called','unlisted'],[0,2,0,2,5,3,5,6],['ROOT','det','dobj','prep','det','pobj','acl','oprd'],['VERB','DET','NOUN','ADP','DET','NOUN','VERB','NOUN'],['choose','a','shirt','with','a',field,'call','unlisted'])
 v=meaning.interpret(d.text,d)
 assert not v['selection_permitted'] and v['document'] is None
 assert any(i['code']=='unrepresented_named_'+field for i in v['issues'])


@pytest.mark.parametrize('ident,qualified',[('Z13',True),('Z13',False),('Z18',True),('Z18',False)])
def test_retained_request_uses_actual_owned_registered_evidence(mixed,monkeypatch,ident,qualified):
 from app.infrastructure.workflow_runtime import configure_local_workflow
 from app.application.recommendation import registered_recommendations as registered
 from tests.test_description_persistence import body
 client,old,pid,ids,_,_=mixed
 monkeypatch.setenv('SMART_WARDROBE_DESCRIPTION_PROFILE','description_evidence_v1');configure_local_workflow()
 monkeypatch.setenv(registered.ENV,registered.PROFILE)
 garments=client.get('/api/v1/wardrobe/garments',headers={'X-Wardrobe-Profile-Id':pid}).json()
 uppers=[g for g in garments if g['category'] in ('short_sleeve_top','long_sleeve_top')]
 field,value=('material',['cotton']) if ident=='Z13' else ('secondary_colour','red')
 target=uppers[0]
 # Explicit typed clear makes the missing-evidence control independent of any
 # earlier synthetic setup values. These are disposable, authenticated writes.
 for g in uppers:
  action={'kind':'set','value':value} if qualified and g['id']==target['id'] else {'kind':'clear'}
  response=client.patch('/api/v1/wardrobe/garments/'+g['id'],json=body(g,{field:action}),headers={'X-Wardrobe-Profile-Id':pid})
  assert response.status_code==200,response.text
 store=registered.RegisteredStore();owner=old.catalog['owner_id']
 with store.connection() as c:catalog=store.capture(c,owner,pid)
 assert catalog['fixture']['garments']==[]
 case=BY_ID[ident];understanding=meaning.interpret(case['raw'],doc(case),evidence=case['evidence'])
 assert evaluation.evaluate(understanding,case)['exact']
 selected=soft_selection.select(catalog,understanding['document'],pid,[])
 independent=soft_selection.select(catalog,understanding['document'],pid,[],independent=True)
 assert selected==independent
 if qualified:
  assert selected['hard_status']=='Selected'
  assert ('upper',target['id']) in selected['selection']['selected']
 else:
  assert selected['hard_status']=='InsufficientEvidence'
  assert selected['selection']['selected'] is None


from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle)
