"""General relationship consistency controls, not fashion-accuracy labels."""
import copy
import json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from app.application.outfit_review import assessment_v13 as a
from tests.test_outfit_review_relational_feedback import BANK, fixture, proposal, assess
from tests.test_outfit_review_reasoned_feedback import wardrobe, confirmed, occasion
from tests.test_outfit_review_observation import fact


def validator(proof, context):
    schema=a.decoding_schema(proof,context)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def relation(effect, basis, goal='visual_continuity', mechanism='balance'):
    return {'effect':effect,'basis':basis,'goal':goal,'mechanism':mechanism,'significance':'supporting'}


def test_retained_ka_contradiction_is_rejected_before_and_after_generation():
    raw=json.loads((Path(__file__).parent/'fixtures/outfit_review_relations_rejected_ka.v13.json').read_text())
    proof=confirmed(wardrobe());context=occasion('Library')
    raw['catalog_sha256']=a.prepare(proof,context)[3]['sha256'] # Disposable rebinding only.
    assert list(validator(proof,context).iter_errors(raw))
    with pytest.raises(ValueError,match='Repeated or contradictory'):assess(proof,context,raw)


@pytest.mark.parametrize('reverse',[False,True])
def test_reordering_identical_evidence_cannot_create_a_distinct_tradeoff(reverse):
    proof=confirmed(wardrobe());context=occasion('Library');out=proposal(proof,context)
    basis=['item1.colours','item2.colours','item3.colours']
    other=list(reversed(basis)) if reverse else basis
    out['dimensions'][1].update(anchor='mixed',relationships=[relation('cohesion',basis),relation('competition',other,'focal_balance')])
    assert list(validator(proof,context).iter_errors(out))
    with pytest.raises(ValueError,match='Repeated or contradictory'):assess(proof,context,out)


def test_distinct_mixed_evidence_retains_full_coverage_and_exact_score():
    value=wardrobe();value['items'][0]['colours']=fact('red');value['items'][1]['colours']=fact('green');value['items'][2]['colours']=fact('white')
    proof=confirmed(value);context=occasion('Library');out=proposal(proof,context)
    out['dimensions'][1].update(anchor='mixed',relationships=[relation('cohesion',['item1.colours','item2.colours']),
        relation('competition',['item2.colours','item3.colours'],'focal_balance')])
    validator(proof,context).validate(out)
    result=assess(proof,context,out)
    assert result['rubric']['exact_score']=='275/4'
    assert result['rubric']['weights_redistributed'] is False
    assert len(result['strengths']) and len(result['potential_improvements'])


def test_formal_and_casual_subgroups_can_have_a_legitimate_explicit_code_tradeoff():
    case=copy.deepcopy(next(c for c in BANK['cases'] if c['id']=='confirmed-layer'))
    case.update(style=['formal','formal','casual','casual'],code='formal',context='professional.job_interview',role='candidate')
    proof,context=fixture(case);out=proposal(proof,context)
    positive=['item1.role','item1.style','item2.role','item2.style']
    concern=['item3.role','item3.style','item4.role','item4.style']
    out['dimensions'][0].update(anchor='mixed',relationships=[relation('cohesion',positive,'explicit_dress_code','purpose'),
        relation('purpose_tension',concern,'explicit_dress_code','purpose')])
    validator(proof,context).validate(out)
    result=assess(proof,context,out)
    assert result['rubric']['exact_score']=='65'
    assert 'explicit formal' in result['sections'][0]['text']


@pytest.mark.parametrize('case',BANK['cases'],ids=lambda c:c['id'])
def test_diverse_primary_judgments_need_no_artificial_strength_concern_or_advice(case):
    proof,context=fixture(case);out=proposal(proof,context,case=case)
    validator(proof,context).validate(out)
    result=assess(proof,context,out)
    assert out['advice']==[] and result['suggestions']==[]
    if not case.get('occasion_effect'):assert result['potential_improvements']==[]
    if case.get('style_effect')=='intentional_contrast':
        assert result['rubric']['dimensions'][2]['score']==75
    if case.get('activity') or case.get('unassessed'):assert result['rubric']['score'] is None


def test_negative_only_occasion_judgment_is_valid_without_manufactured_positive():
    proof,context=fixture(next(c for c in BANK['cases'] if c['id']=='casual-formal-tension'))
    out=proposal(proof,context,case={'occasion_effect':'purpose_tension'})
    validator(proof,context).validate(out)
    assert all(r['effect']=='purpose_tension' for r in out['dimensions'][0]['relationships'])
    assert assess(proof,context,out)['rubric']['dimensions'][0]['score']==25


def test_contrast_alone_cannot_generate_a_competition_score():
    proof=confirmed(wardrobe());context=occasion('Library');out=proposal(proof,context)
    out['dimensions'][1].update(anchor='needs_attention',relationships=[relation('competition',out['dimensions'][1]['evidence_refs'],'focal_balance','contrast')])
    assert list(validator(proof,context).iter_errors(out))
    # Independent canonical reader remains unchanged, including old candidate
    # semantics. The new decoder narrows generation; it never repairs raw output.


def test_role_padding_cannot_generate_fake_mixed_style_evidence():
    case=copy.deepcopy(next(c for c in BANK['cases'] if c['id']=='creative-intentional-mix'))
    proof,context=fixture(case);out=proposal(proof,context)
    all_refs=out['dimensions'][2]['evidence_refs']
    positive=[r for r in all_refs if r!='item1.role'];negative=[r for r in all_refs if r!='item2.role']
    out['dimensions'][2].update(anchor='mixed',relationships=[relation('cohesion',positive),relation('competition',negative)])
    assert list(validator(proof,context).iter_errors(out))


def test_generated_mixed_plans_have_distinct_substantive_evidence_not_score_rules():
    proof=confirmed(wardrobe());context=occasion('Library');schema=a.decoding_schema(proof,context)
    count=0
    for slot in schema['properties']['dimensions']['prefixItems']:
        for branch in slot['anyOf']:
            if branch['properties']['anchor']['const']!='mixed':continue
            required=set(branch['properties']['evidence_refs']['const'])
            for plan in branch['properties']['relationships']['anyOf']:
                p,n=plan['prefixItems'];left=set(p['properties']['basis']['const']);right=set(n['properties']['basis']['const'])
                assert left|right==required
                assert {x for x in left-right if not x.endswith('.role')}
                assert {x for x in right-left if not x.endswith('.role')}
                assert set(p['properties']['effect']['enum'])<=a.POSITIVE
                assert not set(n['properties']['effect']['enum'])&a.POSITIVE
                assert 'contrast' not in n['properties']['mechanism']['enum']
                count+=1
    assert count>0


def test_generation_version_and_neutral_guidance_do_not_change_historical_output_contract():
    proof=confirmed(wardrobe());context=occasion('Library')
    payload=a.request_payload(proof,context)
    assert payload['generation_contract']==a.GENERATION_CONTRACT
    assert payload['version']=='outfit-review-judgments-1.3.0'
    assert 'neutral facts' in payload['neutral_policy']
    assert payload['effect_polarity']['intentional_contrast']=='beneficial'
    result=assess(proof,context)
    assert result['version']=='outfit-review-feedback-1.3.0'
    assert result['rubric']['exact_score']=='75'
