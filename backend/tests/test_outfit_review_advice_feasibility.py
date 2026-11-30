"""D3 procedural eligibility study; no fashion rules or production approval."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_separated_feedback as s


@pytest.fixture(autouse=True)
def no_model_execution_or_network(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('D3 must remain CPU-only, offline and model-free')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    monkeypatch.setattr(urllib.request,'urlopen',forbidden)


@pytest.mark.parametrize('case',['A01','R01','U01','M01','W01','S01'])
def test_d1_d2_and_independent_decisions_unchanged_with_complete_provenance(case):
    d1=s.deterministic_feedback(case);d2=s.concise_feedback(case)
    result=s.advice_feasibility(case)
    assert result['factual_review']==d2 and result['factual_review']['grounded_feedback']==d1
    assert s.deterministic_feedback(case)==d1 and s.concise_feedback(case)==d2
    refs=s.evidence(case)['references']
    for step in result['eligible_offline_next_steps']:
        assert step['premises']=={k:refs[k] for k in step['evidence_ids']}
        assert set(step['garment_ids'])=={id for p in step['premises'].values() for id in p['garment_ids']}
        assert step['status']=='eligible_offline_only' and not step['publication']
        assert step['selection_rule_status']=='proposed_requires_approval'
        assert step['policy_basis'] and step['uncertainty_handling']
        for policy in step['policy_basis'].values():
            path=s.pilot.BACKEND.parent/policy['path']
            assert policy['source_sha256']==sha256(path.read_bytes()).hexdigest()
    assert result['production_advice']==[] and result['production_rule_approval_required']
    assert result['scores'] is None and not result['scoring_performed'] and not result['production_activation']


@pytest.mark.parametrize('case',['A01','W01','M01','S01'])
def test_no_problem_or_advice_manufactured_from_colours_styles_or_alignment(case):
    result=s.advice_feasibility(case)
    assert result['eligible_offline_next_steps']==result['withheld_advice']==[]


def test_r01_conflict_supports_procedural_check_not_a_replacement():
    result=s.advice_feasibility('R01')
    assert len(result['eligible_offline_next_steps'])==1
    step=result['eligible_offline_next_steps'][0]
    assert step['kind']=='check_explicit_requirements'
    assert step['trigger']['requirement']['disposition']=='supported_conflict'
    assert step['text']=='If the stated dress requirement still applies, check the actual organizer requirements before deciding what to change. No replacement has been verified; recorded style labels do not certify venue compliance.'
    assert step['garment_ids']==['R01-g1','R01-g2','R01-g3']
    assert all(step['premises'][f'item{n}.style']['value']==['sporty'] for n in (1,2,3))
    assert step['premises']['item1.colours']['value']==['green']
    assert step['premises']['item2.colours']['value']==['black']
    assert step['premises']['item3.colours']['value']==['white']
    assert [x['kind'] for x in result['withheld_advice']]==['garment_replacement']
    assert 'grey' not in step['text'] and 'replace' not in step['text'].split()


def test_u01_information_actions_do_not_promote_possibilities_or_transfer_patterns():
    result=s.advice_feasibility('U01');steps=result['eligible_offline_next_steps']
    assert len(steps)==3
    by_field={x['trigger']['detail']['attribute']:x for x in steps}
    assert set(by_field)=={'pattern','colours','style'}
    assert by_field['pattern']['garment_ids']==['U01-g1']
    assert by_field['pattern']['premises']['item1.pattern']['value']==['striped','checked']
    assert by_field['colours']['garment_ids']==['U01-g2']
    assert by_field['colours']['premises']['item2.colours']['value']==['blue','grey']
    assert by_field['style']['premises']['item2.style']['state']=='unknown'
    assert 'item1.style' not in by_field['style']['premises']
    assert all('otherwise leave it Unknown' in x['text'] for x in steps)
    assert 'possibilities only' in by_field['colours']['text']
    assert 'possibilities only' in by_field['pattern']['text']
    assert all(x['kind']=='confirm_missing_information' for x in steps)
    assert next(x for x in result['withheld_advice'] if x['kind']=='confirm_missing_attribute')['detail']['attribute']=='category'
    assert 'layer' not in ' '.join(x['text'] for x in steps)


@pytest.mark.parametrize('change',[dict(optional=True),dict(disposition='unresolved'),dict(scope_uncertain=True)])
def test_selector_does_not_promote_optional_unresolved_or_ambiguous_scope(monkeypatch,change):
    review=deepcopy(s.concise_feedback('R01'))
    review['grounded_feedback']['occasion_suitability']['requirements'][0].update(change)
    monkeypatch.setattr(s,'concise_feedback',lambda _:review)
    assert not s.advice_feasibility('R01')['eligible_offline_next_steps']


def test_other_hard_conflict_has_no_invented_action_mapping(monkeypatch):
    _,proof,occasion=s.pilot.load_case('R01')
    group=dict(id='g1',role='upper',quantifier='exists',conditions=[dict(id='c1',attribute='palette_colour',operator='contains_any',values=['black'])])
    occasion=occasion.model_copy(update=dict(requirements=('Required group: '+json.dumps(group),),dress_code=None,formality=None))
    context=s.pilot.source_reader.compile_context(proof,occasion)
    monkeypatch.setattr(s,'evidence',lambda _:deepcopy(context))
    result=s.advice_feasibility('R01')
    assert not result['eligible_offline_next_steps']
    assert result['factual_review']['grounded_feedback']['occasion_suitability']['requirements'][0]['disposition']=='supported_conflict'
    assert result['withheld_advice'][0]['kind']=='requirement_change'


def test_confirmation_action_cannot_relabel_confirmed_evidence_unknown(monkeypatch):
    review=deepcopy(s.concise_feedback('U01'))
    for statement in review['grounded_feedback']['statements']:
        if 'item2.colours' in statement['premises']:statement['premises']['item2.colours']['state']='confirmed'
    monkeypatch.setattr(s,'concise_feedback',lambda _:review)
    with pytest.raises(ValueError,match='unqualified source evidence'):s.advice_feasibility('U01')


def test_repeatability_and_no_model_prose_input():
    assert s.advice_feasibility('U01')==s.advice_feasibility('U01')
    with pytest.raises(TypeError):s.advice_feasibility('A01',raw='Brown footwear always makes this attractive.')
