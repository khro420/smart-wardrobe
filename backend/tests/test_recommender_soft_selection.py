"""Executable authored wardrobe controls, no models or live databases."""
from dataclasses import replace
import pytest
from app.development.recommender_language import soft_selection as soft
from app.development.mixed_wardrobe import core,semantic_model
from tests.test_fashion_compatibility_v2 import frozen,scope
from tests.test_recommender_language_architecture import read

@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    def forbidden(*args):raise AssertionError('No additional NLP execution')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)

def rows():
    upper,_,lower=frozen()[:3]
    def row(original,gid,pattern):
        return replace(original,snapshot=replace(original.snapshot,garment_id=gid,primary_colour='black',style_tags=('casual',)),declaration={**original.declaration,'primary_colour':'black','style':['casual'],'pattern':pattern})
    return (row(upper,'A','stripe'),row(upper,'B','plain'),row(lower,'L','plain'))

def wish(field='pattern',values=('stripe',),negative=True,role='upper',ident='w1'):
    return dict(id=ident,role=role,quantifier='exists',predicates=[dict(id='p1',attribute=field,operator='contains_any' if field in ('style','material') else 'in',values=list(values),negative=negative)],source=dict(kind='authored_typed_control',source_id=ident))

def test_negative_wish_inverts_known_evidence_but_not_unknown():
    a,b,l=rows();r={v.snapshot.garment_id:v for v in (a,b,l)};w=wish()
    assert soft.evaluate((('upper','A'),),w,r,'scope')['state']=='Unsatisfied'
    assert soft.evaluate((('upper','B'),),w,r,'scope')['state']=='Satisfied'
    r['B']=replace(b,declaration={**b.declaration,'pattern':None})
    assert soft.evaluate((('upper','B'),),w,r,'scope')['state']=='Unverifiable'
    assert soft.evaluate((('lower','L'),),w,r,'scope')['state']=='Unsatisfied'

@pytest.mark.parametrize('field,values,negative',[('pattern',('stripe',),True),('style',('casual',),True),('material',('cotton',),True),('primary_colour',('black',),False)])
def test_independent_optional_evaluators_agree(field,values,negative):
    data={v.snapshot.garment_id:v for v in rows()};w=wish(field,values,negative)
    for key in ((('upper','A'),('lower','L')),(('upper','B'),('lower','L'))):
        assert soft.evaluate(key,w,data,'scope')==soft.evaluate(key,w,data,'scope',independent=True)

def test_uncertainty_is_not_assumed_a_wish_failure_or_success():
    assert not soft.dominates(('Satisfied',),('Unverifiable',))
    assert not soft.dominates(('Unverifiable',),('Unsatisfied',))
    assert soft.dominates(('Satisfied','Unverifiable'),('Unsatisfied','Unverifiable'))
    assert not soft.dominates(('Satisfied','Unsatisfied'),('Unsatisfied','Satisfied'))

def test_same_garment_conjunction_cannot_borrow_a_lower_attribute():
    data={v.snapshot.garment_id:v for v in rows()};w=wish(negative=False,values=('plain',))
    assert soft.evaluate((('upper','A'),('lower','L')),w,data,'scope')['state']=='Unsatisfied'

def execute(monkeypatch,wishes,seen=(),independent=False,personal=None):
    data=rows();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:data)
    return soft.select(scope(),read('I need black trousers.'),'wearer',wishes,seen=seen,personal=personal,independent=independent)

def test_negative_preference_and_multiple_wishes_execute_without_hardening(monkeypatch):
    wishes=[wish(),wish('primary_colour',('black',),False,'lower','w2')]
    result=execute(monkeypatch,wishes)
    assert result['selection']['selected']==(('upper','B'),('lower','L'))
    assert [r['state'] for r in result['selection']['wishes']]==['Satisfied','Satisfied']
    assert result['selection']['optional_weights_invented'] is False
    assert len(result['hard_conditions']['conditions']['groups'])==1
    assert result==execute(monkeypatch,wishes,independent=True)

def test_another_optional_outfit_uses_remaining_pool_and_reports_unmet_wish(monkeypatch):
    first=execute(monkeypatch,[wish()]);seen=[first['selection']['selected']]
    second=execute(monkeypatch,[wish()],seen)
    assert second['selection']['selected']!=first['selection']['selected']
    assert second['selection']['wishes'][0]['state']=='Unsatisfied'
    assert second==execute(monkeypatch,[wish()],seen,independent=True)
    exhausted=execute(monkeypatch,[wish()],seen+[second['selection']['selected']])
    assert exhausted['selection']['selected'] is None
    assert exhausted['hard_status']=='RefinementExhausted'

def test_explicit_feedback_cannot_be_overridden_outside_original_budgets(monkeypatch):
    personal=dict(recent=[],feedback=[dict(outfit=[['upper','A'],['lower','L']],verdict='like')])
    result=execute(monkeypatch,[wish()],personal=personal)
    assert result['selection']['selected']==(('upper','A'),('lower','L'))
    assert result['selection']['wishes'][0]['state']=='Unsatisfied'

def test_provenance_scope_and_bounds_are_required():
    w=wish();w.pop('source')
    with pytest.raises(ValueError):soft.validate([w])
    w=wish();w['predicates'][0]['values']=['invented']
    with pytest.raises(ValueError):soft.validate([w])
    with pytest.raises(ValueError):soft.validate([wish(),wish()])

def test_opposing_wishes_are_tradeoffs_not_mandatory_contradictions(monkeypatch):
    result=execute(monkeypatch,[wish(ident='avoid'),wish(negative=False,ident='like')])
    assert result['hard_status']=='Selected'
    assert result['selection']['tradeoffs_unranked']
    assert sorted(r['state'] for r in result['selection']['wishes'])==['Satisfied','Unsatisfied']

def test_diversity_does_not_lose_optional_satisfaction(monkeypatch):
    personal=dict(recent=[dict(outfit=[['upper','B'],['lower','L']])],feedback=[])
    result=execute(monkeypatch,[wish()],personal=personal)
    assert result['selection']['selected']==(('upper','B'),('lower','L'))
    assert result['selection']['wishes'][0]['state']=='Satisfied'

def test_recent_history_varies_only_equivalent_score_and_wish_vectors(monkeypatch):
    data=rows();data=tuple(replace(r,declaration={**r.declaration,'pattern':'plain'}) for r in data)
    monkeypatch.setattr(core,'rows_from_catalog',lambda *_:data)
    personal=dict(recent=[dict(outfit=[['upper','A'],['lower','L']])],feedback=[])
    result=soft.select(scope(),read('I need black trousers.'),'wearer',[wish()],personal=personal)
    assert result['selection']['selected']==(('upper','B'),('lower','L'))
    assert result['selection']['diversity']['scores_unchanged']

def test_absent_wishes_preserve_the_existing_quality_choice(monkeypatch):
    data=rows();monkeypatch.setattr(core,'rows_from_catalog',lambda *_:data)
    document=read('I need black trousers.')
    personal=dict(recent=[dict(outfit=[['upper','A'],['lower','L']])],feedback=[])
    result=soft.select(scope(),document,'wearer',[],personal=personal)
    from app.application.recommendation.quality_policy import QualityRanking,QualityFashion
    original=core.select(scope(),'I need black trousers.','wearer',_interpret=lambda _:document,_fashion=QualityFashion,_quality=QualityRanking(personal))
    assert result['selection']['selected']==tuple(map(tuple,original['selected']['key']))
    assert result['selection']['reason']=='original_no_wish_ranking'
