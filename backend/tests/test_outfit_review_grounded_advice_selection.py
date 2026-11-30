"""D4's two approved offline selectors; no production advice or fashion oracle."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import urllib.request

import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_separated_feedback as s

EXPECTED={
    'A01':'No procedural advice selected.',
    'R01':"For your stated smart-casual requirement, check the organizer's actual requirements before deciding what to change. The recorded appearance conflicts with that request; no replacement or venue compliance is verified.",
    'U01':"Confirm the shirt's pattern and the lower garment's colour and saved style label only if you can establish them; otherwise leave them Unknown. Possible pattern values for the shirt: striped or checked. Possible colour values for the lower garment: blue or grey.",
}


@pytest.fixture(autouse=True)
def no_model_or_network(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('D4 cannot execute model workers or network calls')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    monkeypatch.setattr(urllib.request,'urlopen',forbidden)


@pytest.mark.parametrize('case',EXPECTED)
def test_exact_outputs_and_determinism(case):
    result=s.select_grounded_advice(case)
    assert result['text']==EXPECTED[case]
    assert result==s.select_grounded_advice(case)
    assert len(result['selected_advice'])==(0 if case=='A01' else 1)


@pytest.mark.parametrize('case',['A01','R01','U01','M01','W01','S01'])
def test_preserved_foundations_and_exact_source_policy_bindings(case):
    d1=s.deterministic_feedback(case);d2=s.concise_feedback(case);d3=s.advice_feasibility(case)
    result=s.select_grounded_advice(case)
    assert result['feasibility_study']==d3
    assert result['feasibility_study']['factual_review']==d2
    assert result['feasibility_study']['factual_review']['grounded_feedback']==d1
    assert s.advice_feasibility(case)==d3 and s.concise_feedback(case)==d2 and s.deterministic_feedback(case)==d1
    refs=s.evidence(case)['references']
    for advice in result['selected_advice']:
        assert advice['kind'] in ('check_explicit_requirements','confirm_missing_information')
        assert advice['premises']=={key:refs[key] for key in advice['evidence_ids']}
        assert set(advice['garment_ids'])=={id for p in advice['premises'].values() for id in p['garment_ids']}
        assert advice['eligibility'] and advice['why'] and advice['uncertainty_handling']
        assert advice['status']=='selected_offline_research_only' and not advice['publication']
        for policy in advice['policy_basis'].values():
            assert policy['source_sha256']==sha256((s.pilot.BACKEND.parent/policy['path']).read_bytes()).hexdigest()
    assert result['production_advice']==[] and not result['production_activation']
    assert result['scores'] is None and not result['scoring_performed']
    assert 'no production approval' in result['approval_scope']


@pytest.mark.parametrize('case',['A01','M01','W01','S01'])
def test_no_advice_from_factual_relationships_or_alignment(case):
    assert s.select_grounded_advice(case)['selected_advice']==[]


def test_r01_keeps_the_exact_conflict_and_its_actual_attributes():
    result=s.select_grounded_advice('R01');advice=result['selected_advice'][0]
    requirement=advice['eligibility'][0]['requirement']
    assert requirement['disposition']=='supported_conflict' and not requirement['optional']
    assert advice['premises']['requirement.req1']['value']==s.evidence('R01')['requirements'][0]
    assert 'green t shirt: sporty; black shorts: sporty; white footwear: sporty' in advice['why']
    assert all(advice['premises'][f'item{n}.style']['value']==['sporty'] for n in (1,2,3))
    assert advice['garment_ids']==['R01-g1','R01-g2','R01-g3']
    assert 'grey' not in advice['text'] and 'replace the' not in advice['text']


def test_u01_three_clarifications_become_one_without_cross_garment_transfer():
    result=s.select_grounded_advice('U01');advice=result['selected_advice'][0]
    assert len(advice['eligibility'])==3
    details={x['detail']['evidence_id']:x['detail'] for x in advice['eligibility']}
    assert set(details)=={'item1.pattern','item2.colours','item2.style'}
    assert details['item1.pattern']['garment_id']=='U01-g1'
    assert details['item2.colours']['garment_id']=='U01-g2'
    assert advice['premises']['item1.pattern']['state']=='uncertain'
    assert advice['premises']['item2.colours']['state']=='uncertain'
    assert advice['premises']['item2.style']['state']=='unknown'
    assert advice['text'].count('otherwise leave them Unknown')==1
    assert 'confirmed blue' not in advice['text'] and 'plain shirt' not in advice['text']
    assert 'layer' not in advice['text'] and 'category' not in advice['text']


@pytest.mark.parametrize('case',['R01','U01'])
def test_identical_candidates_are_deduplicated(case,monkeypatch):
    study=s.advice_feasibility(case);expected=s.select_grounded_advice(case)
    study['eligible_offline_next_steps']+=deepcopy(study['eligible_offline_next_steps'])
    monkeypatch.setattr(s,'advice_feasibility',lambda _:study)
    assert s.select_grounded_advice(case)['selected_advice']==expected['selected_advice']


@pytest.mark.parametrize('case',['R01','U01'])
def test_conflicting_duplicate_identity_is_rejected(case,monkeypatch):
    study=s.advice_feasibility(case);duplicate=deepcopy(study['eligible_offline_next_steps'][0])
    duplicate['text']='Contradictory action under the same identity'
    study['eligible_offline_next_steps'].append(duplicate)
    monkeypatch.setattr(s,'advice_feasibility',lambda _:study)
    with pytest.raises(ValueError,match='Contradictory duplicate'):s.select_grounded_advice(case)


@pytest.mark.parametrize('change',[dict(optional=True),dict(scope_uncertain=True),dict(disposition='unresolved')])
def test_bad_conflict_candidate_cannot_bypass_nonoptional_verified_outcome(change,monkeypatch):
    study=s.advice_feasibility('R01')
    study['eligible_offline_next_steps'][0]['trigger']['requirement'].update(change)
    monkeypatch.setattr(s,'advice_feasibility',lambda _:study)
    with pytest.raises(ValueError,match='nonoptional conflict'):s.select_grounded_advice('R01')


@pytest.mark.parametrize('change',[dict(state='confirmed'),dict(garment_id='U01-g2'),dict(possible_values=['red'])])
def test_bad_uncertainty_binding_cannot_be_selected(change,monkeypatch):
    study=s.advice_feasibility('U01')
    study['eligible_offline_next_steps'][0]['trigger']['detail'].update(change)
    monkeypatch.setattr(s,'advice_feasibility',lambda _:study)
    with pytest.raises(ValueError,match='exact unqualified garment'):s.select_grounded_advice('U01')


def test_same_category_names_do_not_merge_physical_garments(monkeypatch):
    context=deepcopy(s.evidence('U01'))
    context['references']['item2.category']['value']=['shirt']
    context['references']['item2.category']['state']='confirmed'
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(context))
    result=s.select_grounded_advice('U01')
    assert 'shirt (U01-g1)' in result['text'] and 'shirt (U01-g2)' in result['text']
    assert result['selected_advice'][0]['garment_ids']==['U01-g1','U01-g2']


def test_no_new_advice_type_or_model_text_input(monkeypatch):
    study=s.advice_feasibility('U01')
    study['eligible_offline_next_steps'][0]['kind']='garment_replacement'
    monkeypatch.setattr(s,'advice_feasibility',lambda _:study)
    with pytest.raises(ValueError,match='two approved offline advice'):s.select_grounded_advice('U01')
    with pytest.raises(TypeError):s.select_grounded_advice('U01',raw='Change to a different colour.')
