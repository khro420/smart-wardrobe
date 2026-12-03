"""Boolean descriptors remain typed; unsupported collar evidence stays Unknown."""
import pytest
import spacy
from app.application.outfit_review import review_conditions,review_source

@pytest.fixture(scope='module')
def syntax():return spacy.load('en_core_web_sm')

@pytest.mark.parametrize('sentence,quantifier',[
    ('I must wear a collared shirt.','exists'),
    ('I must not wear a collared shirt.','none'),
])
def test_collared_is_a_boolean_requirement(syntax,sentence,quantifier):
    doc=syntax(sentence)
    document,reason=review_conditions.compile(sentence,list(doc),named_attributes=True,strict_existentials=True)
    assert reason is None
    group=document['hard_intent']['conditions']['groups'][0]
    assert group['quantifier']==quantifier
    assert {'attribute':'construction_collared','operator':'bool_eq','values':[True]} in group['conditions']

@pytest.mark.parametrize('value',[True,False])
def test_boolean_descriptor_preserves_value(syntax,monkeypatch,value):
    from app.development.mixed_wardrobe import semantic_typed_source
    sentence='I must wear a collared shirt.';doc=syntax(sentence);start=sentence.index('collared')
    monkeypatch.setattr(semantic_typed_source,'descriptor_matches',lambda raw:[(start,start+8,'construction_collared',value)])
    selectors=review_source.selectors(sentence,doc)
    assert selectors[0]['reference_attributes'][0]['value'] is value
    document,reason=review_conditions.compile(sentence,list(doc),named_attributes=True,strict_existentials=True)
    assert reason is None
    predicate=document['hard_intent']['conditions']['groups'][0]['conditions'][1]
    assert predicate=={'attribute':'construction_collared','operator':'bool_eq','values':[value]}

@pytest.mark.parametrize('value',[None,0,'true'])
def test_boolean_validator_rejects_untyped_values(value):
    doc={'hard_intent':{'conditions':{'groups':[{'role':'upper','quantifier':'exists','conditions':[{'attribute':'construction_collared','operator':'bool_eq','values':[value]}]}]}},'optional':None}
    with pytest.raises(ValueError):review_conditions.validate(doc)


def test_negated_adjective_requires_a_noncollared_shirt(syntax):
    sentence='I need a shirt that is not collared.';doc=syntax(sentence)
    document,reason=review_conditions.compile(sentence,list(doc),named_attributes=True,strict_existentials=True)
    assert reason is None
    group=document['hard_intent']['conditions']['groups'][0]
    assert group['quantifier']=='exists'
    assert {'attribute':'construction_collared','operator':'bool_eq','values':[False]} in group['conditions']
