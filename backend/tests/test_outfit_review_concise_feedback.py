"""D2 presentation controls: frozen sources only, with no model execution."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_separated_feedback as s


EXPECTED={
    'A01':'''Outfit overview
Recorded outfit: white shirt, navy trousers, brown footwear and navy jacket. Navy repeats in the trousers and jacket. All items share the saved classic style label.

Layering
The jacket is recorded over the shirt.

Requirement check
No explicit clothing requirement was recorded; no dress code is assumed.''',
    'R01':'''Outfit overview
Recorded outfit: green graphic T-shirt, black shorts and white footwear. All items share the saved sporty style label.

Requirement check
Your explicit smart-casual requirement conflicts with the recorded appearance. This compares saved labels, not verified venue rules.''',
    'U01':'''Outfit overview
Recorded outfit: white shirt and plain lower garment (type unconfirmed). Saved style label: casual on the shirt.

Requirement check
No explicit clothing requirement was recorded; no dress code is assumed.

Missing information
For the shirt, pattern is uncertain (possible values only: striped or checked). For the lower garment (type unconfirmed), category and style are unknown; colour is uncertain (possible values only: blue or grey). Recorded colour relationships cannot be fully compared because some garment colours are unconfirmed; colour harmony is not assessed.''',
}


@pytest.fixture(autouse=True)
def no_execution_or_network(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('D2 is offline and must not launch native workers or use the network')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    monkeypatch.setattr(urllib.request,'urlopen',forbidden)


def section(result,key):return next(x for x in result['sections'] if x['key']==key)


@pytest.mark.parametrize('case',EXPECTED)
def test_exact_concise_outputs_are_deterministic(case):
    result=s.concise_feedback(case)
    assert result['text']==EXPECTED[case]
    assert result==s.concise_feedback(case)
    assert [x['key'] for x in result['sections']]==['overview','layering','requirements','missing']
    assert result['scores'] is None and not result['scoring_performed']
    assert result['suggestions']==[] and not result['production_activation']
    assert not result['model_commentary_published']


@pytest.mark.parametrize('case',['A01','R01','U01','M01','W01','S01'])
def test_complete_d1_and_source_bindings_are_preserved(case):
    before=s.deterministic_feedback(case);result=s.concise_feedback(case)
    assert result['grounded_feedback']==before==s.deterministic_feedback(case)
    refs=s.evidence(case)['references']
    for part in result['sections']:
        for statement in part['statements']:
            assert statement['premises']=={k:refs[k] for k in statement['evidence_ids']}
            assert set(statement['garment_ids'])=={id for p in statement['premises'].values() for id in p['garment_ids']}
            assert statement['evidence_ids']
            if part['key']=='overview':
                for key,premise in statement['premises'].items():
                    if key.endswith(('.colours','.style','.pattern')):assert premise['state']=='confirmed'
    original={x['evidence_id'] for x in before['uncertain_details']}
    shown={x['evidence_id'] for x in result['displayed_uncertainties']}
    omitted={x['evidence_id'] for x in result['omitted_uncertainties']}
    assert shown.isdisjoint(omitted) and shown|omitted==original


def test_u01_same_garment_qualification_and_colour_limit():
    result=s.concise_feedback('U01');overview=section(result,'overview')
    assert 'plain lower garment' in overview['text'] and 'plain shirt' not in overview['text']
    assert all(x not in overview['text'] for x in ('blue','grey','striped','checked'))
    assert section(result,'layering')['text'] is None
    missing=section(result,'missing');assert 'cannot be fully compared' in missing['text']
    upper=next(x for x in missing['statements'] if x['kind']=='uncertainty' and x['garment_ids']==['U01-g1'])
    lower=next(x for x in missing['statements'] if x['kind']=='uncertainty' and x['garment_ids']==['U01-g2'])
    assert upper['premises']['item1.pattern']['state']=='uncertain'
    assert 'item2.pattern' not in upper['premises']
    assert lower['premises']['item2.colours']['state']=='uncertain'
    assert lower['premises']['item2.style']['state']=='unknown'
    assert 'item1.style' not in lower['premises']


@pytest.mark.parametrize('case',['A01','R01'])
def test_irrelevant_sleeve_unknowns_are_retained_without_spamming_the_review(case):
    result=s.concise_feedback(case)
    assert 'sleeve' not in result['text']
    assert section(result,'missing')['text'] is None
    assert result['omitted_uncertainties']
    assert all(x['attribute'] in ('sleeve_length','sleeve_state') for x in result['omitted_uncertainties'])
    assert all(x['reason'] for x in result['omitted_uncertainties'])


def test_explicit_layer_order_is_preserved_without_upper_lower_inference():
    result=s.concise_feedback('A01')
    layer=section(result,'layering')['statements'][0]
    assert layer['garment_ids']==['A01-g1','A01-g4']
    assert layer['premises']['layer1']['value']==dict(over='A01-g4',under='A01-g1')
    assert section(s.concise_feedback('R01'),'layering')['statements']==[]


@pytest.mark.parametrize('case,disposition',[('R01','supported_conflict'),('W01','supported_alignment')])
def test_short_requirement_text_preserves_the_independent_decision(case,disposition):
    result=s.concise_feedback(case)
    statement=section(result,'requirements')['statements'][0]
    record=statement['premises']['requirement.req1']['value']
    assert record['disposition']==disposition
    assert record==s.evidence(case)['requirements'][0]
    assert ('conflicts with' if disposition=='supported_conflict' else 'aligns with') in statement['text']
    assert 'not verified venue rules' in statement['text']


@pytest.mark.parametrize('attribute,values,role,quantifier,optional',[
    ('palette_colour',['red'],'all_selected','none',False),
    ('palette_colour',['red','green'],'upper','exists',False),
    ('palette_colour',['blue'],'lower','exists',True),
    ('material',['cotton'],'upper','exists',False),
    ('sleeve_length',['long'],'upper','exists',False),
])
def test_complex_requirements_keep_scope_negation_or_optionality_and_unresolved_reason(
        monkeypatch,attribute,values,role,quantifier,optional):
    _,proof,occasion=s.pilot.load_case('R01')
    predicates=[dict(id='c1',attribute=attribute,operator='contains_any',values=values)]
    encoded=('Optional wish (not mandatory): '+json.dumps(dict(role=role,quantifier=quantifier,predicates=predicates))
        if optional else 'Required group: '+json.dumps(dict(id='g1',role=role,quantifier=quantifier,conditions=predicates)))
    occasion=occasion.model_copy(update=dict(requirements=(encoded,),dress_code=None,formality=None))
    context=s.pilot.source_reader.compile_context(proof,occasion)
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(context))
    result=s.concise_feedback('R01');base=result['grounded_feedback']
    assert section(result,'requirements')['text']==base['occasion_suitability']['requirements'][0]['text']
    record=base['occasion_suitability']['requirements'][0]
    assert record['role']==role and record['quantifier']==quantifier and record['optional']==optional
    assert record['predicates']==predicates
    if attribute=='sleeve_length':
        assert 'sleeve length' in section(result,'missing')['text']
        assert any(x['attribute']=='sleeve_length' for x in result['displayed_uncertainties'])
        assert all(x['attribute']!='sleeve_length' for x in result['omitted_uncertainties'])


def test_duplicate_garment_categories_remain_distinguishable(monkeypatch):
    context=deepcopy(s.evidence('A01'))
    context['references']['item4.category']['value']=['shirt']
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(context))
    result=s.concise_feedback('A01')
    assert 'shirt (A01-g1)' in result['text'] and 'shirt (A01-g4)' in result['text']
    assert section(result,'layering')['text']=='The shirt (A01-g4) is recorded over the shirt (A01-g1).'


def test_different_saved_styles_do_not_create_a_compatibility_failure():
    result=s.concise_feedback('M01')
    assert all(word in result['text'] for word in ('streetwear','classic','vintage'))
    assert 'conflict' not in result['text'] and 'unsuitable' not in result['text']
    assert not result['grounded_feedback']['occasion_suitability']['requirements']
    with pytest.raises(TypeError):s.concise_feedback('M01',raw='These colours look perfect together.')
