"""Bounded spelling controls; no model execution or garment relabelling."""
from copy import deepcopy
import pytest
from app.application.nlp.consolidated_input import normalize, NONWORDS, VOCABULARY
from app.application.nlp.natural_input_v1 import original_span
from app.application.outfit_review.review_request_v15 import project_sources


@pytest.mark.parametrize('wrong,right',list(NONWORDS.items()))
def test_closed_nonwords_have_unique_supported_corrections_and_original_spans(wrong,right):
    text='I must wear '+wrong+'.';value=normalize(text)
    assert right in value['normalized_text'],value
    edit=next(e for e in value['transformations'] if e['rule']=='unique_supported_nonword')
    assert edit['raw_text']==wrong and edit['candidates']==[right] and right in VOCABULARY
    at=value['normalized_text'].index(right)
    assert original_span(value,at,at+len(right))['text']==wrong
    assert 'must' in value['normalized_text']


@pytest.mark.parametrize('word',['back','bank','short','shirt','smart','formal','not','or','no','must','could','waterproof','shrt','golden'])
def test_valid_words_unknown_values_operators_and_ambiguous_candidates_are_not_guessed(word):
    value=normalize('I want '+word+'.')
    assert not any(e['rule']=='unique_supported_nonword' for e in value['transformations'])


def test_multiple_edits_preserve_operator_and_garment_binding():
    raw='I must wear blak trouesrs and not a florral shirt.';value=normalize(raw)
    assert value['normalized_text']=='i must wear black trousers and not a floral shirt.'
    assert value['original_text']==raw
    assert len([e for e in value['transformations'] if e['rule']=='unique_supported_nonword'])==3
    assert normalize('"blak"')['normalized_text']=='"blak"'


def test_reviewer_does_not_inherit_assistant_case_or_punctuation_rewrites():
    from app.application.nlp.consolidated_input import normalize_review
    assert normalize_review('Is this outfit suitable for shopping?')['normalized_text']=='Is this outfit suitable for shopping?'
    assert normalize_review('Do I look sportty?')['normalized_text']=='Do I look sporty?'


def test_reviewer_original_sources_project_without_transferring_predicates():
    raw='I must wear blak trouesrs.';m=normalize(raw)
    source=dict(field='goal',start=0,end=len(m['normalized_text']),text=m['normalized_text'])
    groups=[dict(role='lower',quantifier='exists',conditions=[dict(attribute='primary_colour',operator='in',values=['black'])])]
    inner=dict(sources=dict(goal=m['normalized_text']),clauses=[dict(source=source,
        document=dict(hard_intent=dict(conditions=dict(groups=groups)),revision='before'))])
    for key in ('intents','occasions','appearance_targets','comparison_scopes','restrictions','unresolved','components','review_objectives'):inner[key]=[]
    before=deepcopy(inner);value=project_sources(inner,dict(goal=m))
    assert inner==before
    assert value['sources']['goal']==raw and value['clauses'][0]['source']['text']==raw
    assert value['clauses'][0]['document']['hard_intent']['conditions']['groups']==groups
    assert value['normalized_interpretation']==inner
