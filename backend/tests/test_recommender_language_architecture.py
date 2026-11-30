"""Retained real parses and labelled authored syntax controls. No NLP execution."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from tests.recommender_quality_replay import BANK,annotations,discrepancies
from tests.recommender_language_replay import BANK as OLD,discrepancies as old_discrepancies
from app.application.nlp.compositional_input_v1 import normalize
from app.development.recommender_language import candidate,coverage,dialogue
from app.development.mixed_wardrobe import semantic_model,core
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.test_fashion_compatibility_v2 import frozen,scope

@pytest.fixture(autouse=True)
def forbid_models(monkeypatch):
    def forbidden(*args):raise AssertionError('No additional model execution authorized')
    monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)

def read(raw):return candidate.interpret(raw,annotations()[normalize(raw)['normalized_text']])

@pytest.mark.parametrize('case',BANK['cases']+OLD['cases'],ids=lambda c:c['id'])
def test_retained_meaning_with_one_supplied_parse_and_no_model(case):
    result=None
    try:result=read(case['raw'])
    except AttributeRequestError:pass
    compare=discrepancies if case in BANK['cases'] else old_discrepancies
    assert not compare(result,case['expected'])
    if result:
        assert result['publication']=='withheld'
        assert all(v['kind']!='unresolved' for v in result['semantic_metadata']['coverage_ledger'])

def mutate(case_id,changes):
    case=next(c for c in BANK['cases'] if c['id']==case_id);old=annotations()[normalize(case['raw'])['normalized_text']]
    # Authored annotation mutation, never described as a real parser prediction.
    words=[changes.get(t.text,t.text) for t in old]
    d=Doc(English().vocab,words=words,spaces=[bool(t.whitespace_) for t in old],heads=[t.head.i for t in old],deps=[t.dep_ for t in old],pos=[t.pos_ for t in old],tags=[t.tag_ for t in old],lemmas=[changes.get(t.text,t.lemma_) for t in old],sent_starts=[t.is_sent_start for t in old])
    return candidate.interpret(d.text,d)

@pytest.mark.parametrize('value,attribute', [('plain','pattern'),('sporty','style'),('cotton','material')])
def test_single_optional_wish_uses_existing_attribute_operators(value,attribute):
    result=mutate('Q22',{'black':value})
    assert result['hard_intent'] is None
    assert any(p['attribute']==attribute and value in p['values'] for p in result['optional']['predicates'])
    assert result['optional']['resolution']['state']=='Active'

def test_optional_style_and_pattern_evidence_uses_independent_existing_comparators():
    from app.development.recommender_language.preferences import validate_predicates
    rows={r.snapshot.garment_id:r for r in frozen()}
    row=frozen()[0];key=(('upper',row.snapshot.garment_id),)
    for field,op,values in [('pattern','in',['plain']),('style','contains_any',list(row.snapshot.style_tags)),('material','contains_any',['cotton'])]:
        wish=dict(role='upper',predicates=[dict(id='s01',attribute=field,operator=op,values=values)])
        validate_predicates('upper',wish['predicates'])
        assert core.optional_value(key,wish,rows,core.digest(scope()),False)==core.optional_value(key,wish,rows,core.digest(scope()),True)

@pytest.mark.parametrize('word', ['waterproof','comfortable','magical'])
def test_unmapped_properties_do_not_become_discardable_context(word):
    with pytest.raises(AttributeRequestError):mutate('Q19',{'plain':word})

def test_negative_optional_attribute_cannot_become_a_mandatory_prohibition():
    from app.development.recommender_language.binding import garments
    doc=Doc(English().vocab,words=['i','prefer','a','black','shirt','without','stripes','.'],
        heads=[1,1,4,4,1,4,5,1],deps=['nsubj','ROOT','det','amod','dobj','prep','pobj','punct'],
        pos=['PRON','VERB','DET','ADJ','NOUN','ADP','NOUN','PUNCT'],lemmas=['i','prefer','a','black','shirt','without','stripe','.'])
    from app.development.mixed_wardrobe.semantic_dialogue_relations import dependency_garments as previous
    hard,_,optional,*_=previous(doc.text,doc)
    assert optional and any(g['quantifier']=='none' for g in hard.to_dict()['groups'])
    with pytest.raises(AttributeRequestError,match='optional_negative_scope_requires_clarification'):garments(doc.text,doc)

def test_missing_optional_material_remains_unverifiable_not_a_requirement():
    from dataclasses import replace
    row=frozen()[0];row=replace(row,declaration={**row.declaration,'material':None})
    wish=dict(role='upper',predicates=[dict(id='s01',attribute='material',operator='contains_any',values=['cotton'])])
    result=core.optional_value((('upper',row.snapshot.garment_id),),wish,{row.snapshot.garment_id:row},core.digest(scope()),False)
    assert result.state=='Unverifiable' and result.support==0

@pytest.mark.parametrize('words,tags,lemmas,deps,heads',[
    (['i','preferred','shirts'],['PRP','VBD','NNS'],['i','prefer','shirt'],['nsubj','ROOT','dobj'],[1,1,1]),
    (['i','must','prefer','shirts'],['PRP','MD','VB','NNS'],['i','must','prefer','shirt'],['nsubj','aux','ROOT','dobj'],[2,2,2,2]),
])
def test_past_preference_and_obligation_do_not_become_current_optional_wishes(words,tags,lemmas,deps,heads):
    from app.development.recommender_language.preferences import check_modality
    doc=Doc(English().vocab,words=words,tags=tags,lemmas=lemmas,deps=deps,heads=heads)
    with pytest.raises(AttributeRequestError):check_modality(doc,dict(role='upper'))

def test_optional_conjunction_is_not_completed_by_another_garment():
    from dataclasses import replace
    upper,_,lower=frozen()[:3]
    upper=replace(upper,declaration={**upper.declaration,'pattern':'stripe'})
    wish=dict(role='upper',predicates=[dict(id='s01',attribute='pattern',operator='in',values=['plain'])])
    result=core.optional_value((('upper',upper.snapshot.garment_id),('lower',lower.snapshot.garment_id)),wish,{upper.snapshot.garment_id:upper,lower.snapshot.garment_id:lower},core.digest(scope()),False)
    assert result.state=='Unsatisfied'

def test_source_identity_is_not_optional():
    case=BANK['cases'][0]
    with pytest.raises(AttributeRequestError):candidate.interpret(case['raw']+' please',annotations()[normalize(case['raw'])['normalized_text']])

def bound():
    d=read('I need black trousers.')
    return dialogue.bind(d,owner='owner',wearer='wearer',parent_id='parent',catalog_sha256='a'*64)

def turn(base,edit=None,operation='alternative',**changes):
    return dialogue.compose(base,edit,operation=operation,**(dict(owner='owner',wearer='wearer',parent_id='parent',catalog_sha256='a'*64)|changes))

def test_alternative_preserves_every_hard_and_optional_unit():
    base=bound();before=deepcopy(base);p=turn(base)
    assert p['hard_conditions']==base['document']['hard_intent']['conditions']
    assert p['requires_authenticated_parent_verification'] and p['publication']=='withheld'
    assert base==before

@pytest.mark.parametrize('change',[dict(owner='other'),dict(wearer='other'),dict(parent_id='other'),dict(catalog_sha256='b'*64)])
def test_dialogue_cannot_cross_identity_scope(change):
    with pytest.raises(ValueError):turn(bound(),**change)

def test_addition_keeps_original_requirement_and_separate_source_provenance():
    base=bound();edit=mutate('Q19',{'black':'white'})
    p=turn(base,edit,operation='add_conditions')
    assert p['hard_conditions']['groups'][0]==base['document']['hard_intent']['conditions']['groups'][0]
    assert len(p['source_documents'])==2 and len({x['condition_id'] for x in p['condition_sources']})==len(p['condition_sources'])
    assert {r['source_document_sha256'] for r in p['condition_sources']}==set(p['source_documents'])

def test_optional_edit_cannot_remove_a_hard_prohibition_or_requirement():
    base=bound();edit=mutate('Q22',{'black':'navy'})
    p=turn(base,edit,operation='replace_optional')
    assert p['hard_conditions']==base['document']['hard_intent']['conditions']
    assert p['requires_optional_resolution']
    with pytest.raises(dialogue.TurnClarification):turn(base,base['document'],operation='replace_optional')

def test_multiple_wishes_are_not_silently_reprioritized():
    d=mutate('Q22',{'black':'navy'});base=dialogue.bind(d,owner='owner',wearer='wearer',parent_id='parent',catalog_sha256='a'*64)
    with pytest.raises(dialogue.TurnClarification):turn(base,mutate('Q22',{'black':'white'}),operation='add_conditions')

def test_parent_tampering_and_implicit_edit_are_rejected():
    b=bound();b['document']['request']['intent']='fabricated'
    with pytest.raises(ValueError):turn(b)
    with pytest.raises(dialogue.TurnClarification):turn(bound(),read('I need black trousers.'))

def test_retained_another_request_is_meaningful_with_a_verified_parent_scope():
    raw=next(c['raw'] for c in BANK['cases'] if c['id']=='Q33');doc=annotations()[normalize(raw)['normalized_text']]
    with pytest.raises(AttributeRequestError):candidate.interpret(raw,doc)
    b=bound();scope=dict(owner='owner',wearer='wearer',parent_id='parent',catalog_sha256='a'*64)
    plan=dialogue.alternative_from_source(b,raw,doc,**scope)
    assert plan['operation']=='alternative' and plan['hard_conditions']==b['document']['hard_intent']['conditions']
    assert plan['requires_fresh_selection'] and plan['requires_authenticated_parent_verification']

def test_pending_validation_is_distinct_and_keeps_real_parent_identities():
    data=json.loads((Path(__file__).parent/'fixtures/recommender_language_acceptance_pending.json').read_text())
    assert data['status']=='frozen_unexecuted' and data['maximum_new_utterances']==60
    assert len(data['cases'])==len({c['raw'] for c in data['cases']})==60
    old_text={c['raw'].casefold() for c in BANK['cases']+OLD['cases']}
    assert all(c['raw'].casefold() not in old_text for c in data['cases'])
    for c in data['cases']:
        if c['family']=='dialogue':assert c['expected']['parent_case_id'] in {r['id'] for r in BANK['cases']}

def test_unknown_and_operator_coverage_is_not_a_stopword_bypass():
    d=Doc(English().vocab,words=['waterproof','if','not'],pos=['ADJ','SCONJ','PART'],heads=[0,0,0],deps=['ROOT','mark','neg'])
    with pytest.raises(coverage.Clarification) as caught:coverage.finish(d,[],{'waterproof'},True)
    # Even an accidentally added speech word cannot hide logical operators.
    assert {r['text'] for r in caught.value.unresolved}>={'if','not'}
