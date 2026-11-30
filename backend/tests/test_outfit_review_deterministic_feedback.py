"""Offline D1 source presentation, not fashion-accuracy or model evaluation."""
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
    'A01':'''Reviewed inventory: shirt, trousers, footwear, and jacket.
Recorded colours: white on the shirt; navy shared by the trousers and the jacket; brown on the footwear.
Recorded style labels: classic shared by the shirt, the trousers, the footwear, and the jacket.
Recorded patterns: plain shared by the shirt, the trousers, the footwear, and the jacket.
The jacket is recorded over the shirt.
For the shirt, sleeve length and sleeve state are unknown.
For the jacket, sleeve length and sleeve state are unknown.
No explicit clothing requirement was recorded; no dress code is assumed.''',
    'R01':'''Reviewed inventory: t shirt, shorts, and footwear.
Recorded colours: green on the t shirt; black on the shorts; white on the footwear.
Recorded style labels: sporty shared by the t shirt, the shorts, and the footwear.
Recorded patterns: graphic on the t shirt; plain shared by the shorts and the footwear.
For the t shirt, sleeve length and sleeve state are unknown.
Explicit requirement (smart_casual): the scoped, recorded appearance conflicts with that request (green t shirt: sporty; black shorts: sporty; white footwear: sporty). This is an appearance comparison, not certified event compliance.''',
    'U01':'''Reviewed inventory: shirt and lower garment (type unconfirmed).
Recorded colours: white on the shirt.
Recorded style labels: casual on the shirt.
Recorded patterns: plain on the lower garment (type unconfirmed).
For the shirt, sleeve length and sleeve state are unknown; pattern is uncertain (possible values only: striped or checked).
For the lower garment (type unconfirmed), category and style are unknown; colour is uncertain (possible values only: blue or grey).
No explicit clothing requirement was recorded; no dress code is assumed.''',
}


@pytest.fixture(autouse=True)
def no_native_worker_or_network(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('D1 must not execute a model or network request')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    monkeypatch.setattr(urllib.request,'urlopen',forbidden)


@pytest.mark.parametrize('case',EXPECTED)
def test_exact_readable_outputs_and_repeatability(case):
    result=s.deterministic_feedback(case)
    assert result['text']==EXPECTED[case]
    assert result==s.deterministic_feedback(case)
    assert result['suggestions']==result['subjective_interpretations']==[]
    assert result['scores'] is None and not result['scoring_performed']
    assert not result['model_commentary_published'] and not result['production_activation']


@pytest.mark.parametrize('case',['A01','R01','U01','M01','W01','S01'])
def test_every_statement_retains_exact_source_members_state_and_origin(case):
    c=s.evidence(case);result=s.deterministic_feedback(case)
    assert result['source_sha256']==c['input_sha256']
    assert result['confirmation_sha256']==c['confirmation_sha256']
    assert result['full_confirmation_sha256']==c['full_confirmation_sha256']
    assert result['source_identities']=={key:value['sha256'] for key,value in s.pilot.load_case(case)[0]['sources'].items()}
    assert result['source_kind']==s.pilot.load_case(case)[0]['source_kind']
    assert 'synthetic' in result['source_kind'].lower()
    for statement in result['statements']:
        assert statement['evidence_ids'] and set(statement['evidence_ids'])==set(statement['premises'])
        assert statement['premises']=={key:c['references'][key] for key in statement['evidence_ids']}
        expected={id for p in statement['premises'].values() for id in p['garment_ids']}
        assert set(statement['garment_ids'])==expected
        for p in statement['premises'].values():
            if p['kind'] in ('visual','layer'):assert p['origin']
        if statement['kind'].startswith('recorded_'):
            # Unknown category may label a role, but never supply an attribute.
            attr={'recorded_colours':'colours','recorded_style':'style','recorded_pattern':'pattern'}.get(statement['kind'])
            if attr:
                assert all(p['state']=='confirmed' for key,p in statement['premises'].items() if key.endswith('.'+attr))


def test_u01_no_cross_member_pattern_transfer_or_possible_colour_promotion():
    result=s.deterministic_feedback('U01')
    pattern=next(x for x in result['statements'] if x['kind']=='recorded_pattern')
    assert pattern['garment_ids']==['U01-g2']
    assert 'item2.pattern' in pattern['premises'] and 'item1.pattern' not in pattern['premises']
    facts=' '.join(x['text'] for x in result['statements'] if x['kind'].startswith('recorded_'))
    assert all(word not in facts for word in ('blue','grey','striped','checked','layer'))
    uncertain={x['garment_ids'][0]:x for x in result['statements'] if x['kind']=='uncertainty'}
    assert uncertain['U01-g1']['premises']['item1.pattern']['value']==['striped','checked']
    assert uncertain['U01-g2']['premises']['item2.colours']['state']=='uncertain'
    assert uncertain['U01-g2']['premises']['item2.style']['state']=='unknown'
    assert 'casual' not in uncertain['U01-g2']['text']


@pytest.mark.parametrize('case,layer_count',[('A01',1),('M01',1),('R01',0),('U01',0)])
def test_layers_only_from_explicit_ordered_records(case,layer_count):
    result=s.deterministic_feedback(case)
    layers=[x for x in result['statements'] if x['kind']=='recorded_layer']
    assert len(layers)==layer_count
    if layers:
        assert layers[0]['premises']['layer1']['value']==dict(over=case+'-g4',under=case+'-g1')
        assert 'jacket' in layers[0]['text'] and 'over' in layers[0]['text']


@pytest.mark.parametrize('case,disposition',[('R01','supported_conflict'),('W01','supported_alignment')])
def test_existing_independent_requirement_decisions_and_explanations_unchanged(case,disposition):
    base=s.factual_view(case);result=s.deterministic_feedback(case)
    assert result['occasion_suitability']==base['occasion_suitability']
    req=result['occasion_suitability']['requirements'][0]
    assert req['disposition']==disposition
    statement=next(x for x in result['statements'] if x['kind']=='requirement')
    assert statement['text']==req['text']
    assert set(req['evidence_ids'])<=set(statement['evidence_ids'])
    assert statement['premises']['requirement.'+req['id']]['value']['disposition']==disposition
    if case=='R01':
        assert all('item'+str(n)+'.colours' in statement['premises'] for n in (1,2,3))
        assert 'grey' not in result['text'] and 'body' not in result['text']


def test_different_styles_and_patterns_are_not_a_penalty_or_compatibility_rule():
    result=s.deterministic_feedback('M01')
    assert 'streetwear' in result['text'] and 'classic' in result['text'] and 'vintage' in result['text']
    assert 'graphic' in result['text'] and 'checked' in result['text']
    assert 'conflict' not in result['text'] and 'unsuitable' not in result['text']
    assert not result['occasion_suitability']['requirements'] and not result['suggestions']


def test_repeated_category_names_remain_member_specific(monkeypatch):
    c=deepcopy(s.evidence('A01'))
    c['references']['item4.category']['value']=['shirt']
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(c))
    result=s.deterministic_feedback('A01')
    assert 'shirt (A01-g1)' in result['text'] and 'shirt (A01-g4)' in result['text']
    layer=next(x for x in result['statements'] if x['kind']=='recorded_layer')
    assert layer['text']=='The shirt (A01-g4) is recorded over the shirt (A01-g1).'


def test_palette_sets_not_falsely_equated_or_multicoloured_called_one_hue(monkeypatch):
    c=deepcopy(s.evidence('A01'))
    c['references']['item2.colours']['value']=['navy','white']
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(c))
    text=s.deterministic_feedback('A01')['text']
    assert 'navy and white on the trousers' in text
    assert 'navy shared by the trousers and the jacket' not in text
    c['references']['item2.colours']['value']=['multicoloured']
    c['references']['item4.colours']['value']=['multicoloured']
    assert 'multicoloured shared' not in s.deterministic_feedback('A01')['text']


def test_source_hash_mismatch_fails_before_rendering(tmp_path,monkeypatch):
    bank=json.loads(s.pilot.BANK.read_text(encoding='utf-8'))
    row=next(x for x in bank['cases'] if x['id']=='A01')
    row['sources']['PROOF.json']['raw_utf8']+=' '
    path=tmp_path/'changed.json';path.write_text(json.dumps(bank),encoding='utf-8')
    monkeypatch.setattr(s.pilot,'BANK',path)
    with pytest.raises(ValueError,match='Frozen source changed'):s.deterministic_feedback('A01')


def test_output_is_detached_and_does_not_admit_model_prose():
    baseline=s.deterministic_feedback('R01')
    result=s.deterministic_feedback('R01')
    result['statements'][0]['premises'].clear()
    result['occasion_suitability']['requirements'][0]['disposition']='supported_alignment'
    assert s.deterministic_feedback('R01')==baseline
    with pytest.raises(TypeError):s.deterministic_feedback('R01',raw='Everyone looks business formal.')


@pytest.mark.parametrize('attribute,values,role,quantifier,optional,expected',[
    ('material',['cotton'],'upper','exists',False,'unresolved'),
    ('palette_colour',['red'],'all_selected','none',False,'supported_alignment'),
    ('palette_colour',['red','green'],'upper','exists',False,'supported_alignment'),
    ('palette_colour',['black'],'upper','exists',False,'supported_conflict'),
    ('palette_colour',['blue'],'lower','exists',True,'supported_conflict'),
])
def test_scoped_negative_or_optional_and_unknown_requirements_keep_full_meaning(
        monkeypatch,attribute,values,role,quantifier,optional,expected):
    _,proof,occasion=s.pilot.load_case('R01')
    group=dict(id='g1',role=role,quantifier=quantifier,
        conditions=[dict(id='x1',attribute=attribute,operator='contains_any',values=values)])
    encoded=('Optional wish (not mandatory): '+json.dumps(dict(role=role,quantifier=quantifier,predicates=group['conditions']))
        if optional else 'Required group: '+json.dumps(group))
    occasion=occasion.model_copy(update=dict(requirements=(encoded,),dress_code=None,formality=None))
    c=s.pilot.source_reader.compile_context(proof,occasion)
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(c))
    result=s.deterministic_feedback('R01')
    req=result['occasion_suitability']['requirements'][0]
    assert req['disposition']==expected and req['optional']==optional
    assert req['role']==role and req['quantifier']==quantifier
    assert req['predicates']==group['conditions']
    assert next(x['text'] for x in result['statements'] if x['kind']=='requirement')==req['text']
    assert not result['suggestions'] and result['scores'] is None
