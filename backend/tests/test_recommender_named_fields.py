"""Named-slot safety over synthetic parser shapes, with all model loads forbidden."""
import pytest
from app.development.recommender_language import meaning,evaluation
from app.development.mixed_wardrobe import semantic_model
from tests.test_recommender_meaning import synthetic

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No pretrained execution in named-field controls')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
    import spacy
    monkeypatch.setattr(spacy,'load',forbidden)

def example(field,value,pos='ADJ',dep='nsubj',negative=False):
    words=['the','shirt',"'s",field,'must','be']+(['not'] if negative else [])+[value]
    last=len(words)-1
    return synthetic(words,[1,3,1,last,last,last]+([last] if negative else [])+[last],['det','poss','case',dep,'aux','auxpass']+(['neg'] if negative else [])+['ROOT'],['DET','NOUN','PART','NOUN','AUX','AUX']+(['PART'] if negative else [])+[pos])

@pytest.mark.parametrize('field',['colour','pattern','style','material','neckline','silhouette'])
@pytest.mark.parametrize('pos',['ADJ','VERB','NOUN'])
@pytest.mark.parametrize('dep',['nsubj','nsubjpass','dobj'])
def test_unknown_declared_values_never_disappear(field,pos,dep):
    d=example(field,'unlisted',pos,dep);v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['document'] is None
    assert any(q['code'].startswith('unrepresented_named_') for q in v['issues'])

@pytest.mark.parametrize('field,value,canonical',[('colour','navy','primary_colour'),('pattern','plain','pattern'),('style','classic','style'),('material','cotton','material'),('neckline','round','neckline'),('silhouette','regular','silhouette')])
@pytest.mark.parametrize('pos',['ADJ','VERB','NOUN'])
@pytest.mark.parametrize('negative',[False,True])
def test_valid_named_values_keep_scope_and_polarity(field,value,canonical,pos,negative):
    d=example(field,value,pos,negative=negative);v=meaning.interpret(d.text,d)
    assert v['selection_permitted'],v['issues']
    bound=[g for g in evaluation.conditions(v) if any(p['attribute']==canonical and p['values']==[value] for p in g['conditions'])]
    assert len(bound)==1 and bound[0]['role']=='upper'
    assert bound[0]['quantifier']==('none' if negative else 'exists')

def test_wrong_axis_value_does_not_transfer_into_another_attribute():
    d=example('pattern','navy');v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert not any(p['attribute']=='primary_colour' for g in evaluation.conditions(v) for p in g['conditions'])

def test_declared_secondary_colour_keeps_its_identity():
    d=synthetic(['the','shirt',"'s",'secondary','colour','must','be','white'],[1,4,1,4,7,7,7,7],['det','poss','case','amod','nsubj','aux','auxpass','ROOT'],['DET','NOUN','PART','ADJ','NOUN','AUX','AUX','ADJ'])
    v=meaning.interpret(d.text,d);assert v['selection_permitted'],v['issues']
    fields=[p['attribute'] for g in evaluation.conditions(v) for p in g['conditions']]
    assert 'secondary_colour' in fields and 'primary_colour' not in fields

def test_named_alternatives_keep_same_member_and_boolean_operator():
    d=synthetic(['the','shirt',"'s",'pattern','must','be','plain','or','floral'],[1,3,1,5,5,5,5,6,6],['det','poss','case','nsubj','aux','ROOT','acomp','cc','conj'],['DET','NOUN','PART','NOUN','AUX','AUX','ADJ','CCONJ','ADJ'])
    v=meaning.interpret(d.text,d);assert v['selection_permitted'],v['issues']
    fields=[p for g in evaluation.conditions(v) for p in g['conditions'] if p['attribute']=='pattern']
    assert len(fields)==1 and fields[0]['values']==['floral','plain']

def test_known_value_does_not_hide_unknown_conjunct():
    d=synthetic(['the','shirt',"'s",'pattern','must','be','plain','or','unlisted'],[1,3,1,5,5,5,5,6,6],['det','poss','case','nsubj','aux','ROOT','acomp','cc','conj'],['DET','NOUN','PART','NOUN','AUX','AUX','ADJ','CCONJ','VERB'])
    v=meaning.interpret(d.text,d);assert not v['selection_permitted']
    assert any(q['code']=='unrepresented_named_pattern' for q in v['issues'])

@pytest.mark.parametrize('field,value,canonical',[('colour','navy','primary_colour'),('pattern','plain','pattern'),('style','classic','style'),('material','cotton','material'),('silhouette','regular','silhouette')])
def test_possession_on_value_does_not_erase_the_named_axis(field,value,canonical):
    d=synthetic(['make','the','shirt',"'s",field,value],[0,2,5,2,5,0],['ROOT','det','poss','case','compound','dobj'],['VERB','DET','NOUN','PART','NOUN','NOUN'])
    v=meaning.interpret(d.text,d);assert v['selection_permitted'],v['issues']
    assert any(p['attribute']==canonical and p['values']==[value] for g in evaluation.conditions(v) for p in g['conditions'])

@pytest.mark.parametrize('field',['colour','pattern','style','material','neckline','silhouette'])
def test_misattached_possession_cannot_hide_an_unknown_value(field):
    d=synthetic(['make','the','shirt',"'s",field,'unlisted'],[0,2,5,2,5,0],['ROOT','det','poss','case','compound','dobj'],['VERB','DET','NOUN','PART','NOUN','NOUN'])
    v=meaning.interpret(d.text,d);assert not v['selection_permitted']
    assert any(q['code'].startswith('unrepresented_named_') for q in v['issues'])

@pytest.mark.parametrize('prep_owner',[0,4])
def test_declared_colour_revision_keeps_its_prepositional_value(prep_owner):
    d=synthetic(['change','the','shirt',"'s",'colour','to','blue'],[0,2,4,2,0,prep_owner,5],['ROOT','det','poss','case','dobj','prep','pobj'],['VERB','DET','NOUN','PART','NOUN','ADP','ADJ'])
    v=meaning.interpret(d.text,d);assert v['selection_permitted'],v['issues']
    assert any(p['attribute']=='primary_colour' and p['values']==['blue'] for g in evaluation.conditions(v) for p in g['conditions'])

def test_new_unknown_requirement_is_not_mistaken_for_a_retained_reference():
    d=synthetic(['the','shirt',"'s",'material','requirement','must','be','unlisted'],[1,4,1,4,7,7,7,7],['det','poss','case','compound','nsubj','aux','auxpass','ROOT'],['DET','NOUN','PART','NOUN','NOUN','AUX','AUX','ADJ'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted']
    assert any(q['code']=='unrepresented_named_material' for q in v['issues'])

@pytest.mark.parametrize('value,permitted',[('blue',True),('unlisted',False)])
def test_declared_revision_value_mistagged_as_an_infinitival_verb(value,permitted):
    d=synthetic(['switch','the','shirt',"'s",'colour','to',value],[0,2,4,2,0,6,0],['ROOT','det','poss','case','dobj','aux','advcl'],['VERB','DET','NOUN','PART','NOUN','PART','VERB'])
    v=meaning.interpret(d.text,d)
    assert v['selection_permitted'] is permitted
    if not permitted:assert any(q['code']=='unrepresented_named_primary_colour' for q in v['issues'])

@pytest.mark.parametrize('field',['name','condition'])
def test_stored_named_fields_without_supported_prose_values_are_not_silently_omitted(field):
    d=example(field,'unlisted');v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['document'] is None
    assert any(q['code'].startswith('unrepresented_named_') for q in v['issues'])

@pytest.mark.parametrize('field',['temperature','dominance','palette'])
def test_qualified_colour_field_unknown_does_not_become_primary_colour(field):
    d=synthetic(['the','shirt',"'s",'colour',field,'must','be','unlisted'],[1,4,1,4,7,7,7,7],['det','poss','case','compound','nsubj','aux','auxpass','ROOT'],['DET','NOUN','PART','NOUN','NOUN','AUX','AUX','VERB'])
    v=meaning.interpret(d.text,d)
    assert not v['selection_permitted'] and v['document'] is None
    assert any(q['code'].startswith('unrepresented_named_') for q in v['issues'])
