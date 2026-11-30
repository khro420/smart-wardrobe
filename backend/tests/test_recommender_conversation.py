"""Retained real dependencies plus independent boundary controls; CPU-only."""
from copy import deepcopy
import pytest
from app.development.mixed_wardrobe import semantic_conversation as reader,semantic_appearance as historical,semantic_conversation_relations as relations
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.recommender_language_replay import BANK,install,discrepancies,annotations


@pytest.fixture(autouse=True)
def replay_only(monkeypatch):install(monkeypatch)


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_retained_language_expectations_without_new_model_execution(case):
    document=None
    try:document=reader.document(case['raw'],reader.propose(case['raw']))
    except AttributeRequestError:pass
    assert not discrepancies(document,case['expected'])
    if document:
        for span in document['original_hard_spans']:
            assert case['raw'][span['start']:span['end']]==span['text']


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_original_grammar_outcomes_remain_frozen(case):
    document=None
    try:document=historical.document(case['raw'],historical.propose(case['raw']))
    except AttributeRequestError:pass
    assert (not discrepancies(document,case['expected']))==case['passed']
    assert historical.identity()=='4506f77aa3411f2e5483b52c14e6491af54fb0b44cfb05ebb057fae7cb06166e'


def test_conjoined_attributes_share_one_physical_member_and_exact_spans():
    case=next(c for c in BANK['cases'] if c['id']=='N26')
    d=reader.document(case['raw'],reader.propose(case['raw']))
    groups=d['hard_intent']['conditions']['groups']
    assert len(groups)==1 and groups[0]['role']=='upper'
    assert {c['attribute'] for c in groups[0]['conditions']}=={'category','primary_colour','pattern'}
    changed=reader.propose(case['raw']);changed['analysis']['hard']['groups'][0]['conditions'].pop()
    with pytest.raises(AttributeRequestError):reader.document(case['raw'],changed)


def changed_doc(source,replacements):
    """Explicit mutation controls, not additional real language validation."""
    from spacy.tokens import Doc
    doc=annotations()[source];words=[replacements.get(t.i,t.text) for t in doc]
    return Doc(doc.vocab,words=words,spaces=[bool(t.whitespace_) for t in doc],
        heads=[t.head.i for t in doc],deps=[t.dep_ for t in doc],pos=[t.pos_ for t in doc],
        tags=[t.tag_ for t in doc],lemmas=[replacements.get(t.i,t.lemma_) for t in doc])


@pytest.mark.parametrize('replacement',['white','waterproof'])
def test_same_attribute_and_unknown_descriptors_do_not_gain_conjunction_license(replacement):
    source='i need a shirt that is black and plain.'
    doc=changed_doc(source,{8:replacement})
    result=relations.garments(doc.text,doc)
    assert not any(c['reason']=='same_member_attribute_conjunction' for c in result[3])


def test_if_context_has_explicit_conditional_provenance():
    case=next(c for c in BANK['cases'] if c['id']=='N36')
    d=reader.document(case['raw'],reader.propose(case['raw']))
    assert d['semantic_metadata']['context_relation']=='conditional_requested_occasion'
    assert d['hard_intent'] is None
    assert d['request']['context']['role']['values']==['presenter']


@pytest.mark.parametrize('replacement',[(4,'you'),(0,'buy'),(3,'unless'),(5,'might')])
def test_condition_scope_foreign_actor_and_purchase_are_not_licensed(replacement):
    source="suggest an outfit if i'm giving a presentation at university."
    doc=changed_doc(source,dict([replacement]))
    assert relations.occasion_links(doc,'academic.presentation',[doc[8]],[],None)==[]


def test_garment_condition_inside_if_cannot_become_unconditional():
    doc=annotations()["suggest an outfit if i'm giving a presentation at university."]
    assert relations.occasion_links(doc,'academic.presentation',[doc[8]],[{'start':doc[8].idx,'end':doc[8].idx+len(doc[8])}],None)==[]


def test_historical_grammar_and_fashion_registrations_keep_exact_identities():
    from importlib import import_module
    from app.development.mixed_wardrobe.store import Store
    from app.development.mixed_wardrobe.fashion_contract import versions
    for name in ('semantic_constraint','semantic_reliability','semantic_structured','semantic_unified','semantic_appearance'):
        contract=import_module('app.development.mixed_wardrobe.'+name+'_contract')
        assert Store.grammar_for(contract.VERSION)==contract.GRAMMAR_SHA256
        assert contract.VERSION in versions()
