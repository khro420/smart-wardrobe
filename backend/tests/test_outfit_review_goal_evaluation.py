"""Experimental E3 goal relationships, not human fashion-accuracy evidence."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_goal_evaluation as e


@pytest.fixture(autouse=True)
def cpu_only(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('No native worker or network in E3')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    monkeypatch.setattr(urllib.request,'urlopen',forbidden)


def assessment(result,criterion):return next(x for x in result['qualified_fashion_interpretations'] if x['criterion_id']==criterion)
def scopes(case):return [x['id'] for x in e.foundation.evidence(case)['inventory']]
def goal(case,criterion,direction,**kwargs):return e.research_goal(criterion,direction,scopes(case),**kwargs)


@pytest.mark.parametrize('case,style_status',[
    ('A01','plausibly_supports_stated_goal'),('R01','plausibly_supports_stated_goal'),
    ('U01','unresolved'),('M01','plausibly_supports_stated_goal')])
def test_declared_hypothetical_overlays_and_source_provenance(case,style_status):
    before=e.foundation.concise_feedback(case);ctx=e.foundation.evidence(case)
    goals=e.sources()['hypothetical_goal_overlays'][case]
    result=e.evaluate_frozen(case,goals)
    assert assessment(result,'palette_goal_cohesion')['status']=='unresolved'
    assert assessment(result,'style_goal_relationship')['status']==style_status
    assert result['factual_review']==before==e.foundation.concise_feedback(case)
    assert result['independent_requirement_outcomes']==ctx['requirements']
    assert result['confirmed_garment_facts']=={k:v for k,v in ctx['references'].items() if v['kind']=='visual' and v['state']=='confirmed'}
    assert result['source_provenance']['context_sha256']==ctx['input_sha256']
    assert result['simulation_only'] and 'synthetic' in result['evidence_class']
    assert result['scores'] is None and not result['scoring_performed']
    assert not result['production_activation'] and not result['production_advice']
    assert result['human_validation_credit']==0 and not result['criteria_human_validated']
    assert result['implementation_sha256']==sha256(Path(e.__file__).read_bytes()).hexdigest()
    for judgment in result['qualified_fashion_interpretations']:
        assert judgment['premises']=={k:ctx['references'][k] for k in judgment['evidence_refs']}
        assert not judgment['human_validated']
        assert judgment['rule_version']==e.RULE_VERSION
        assert judgment['criterion_sha256']==e.sources()['files'][e.CARDS[judgment['criterion_id']]]['sha256']
    assert result==e.evaluate_frozen(case,goals)


@pytest.mark.parametrize('case',['A01','R01','U01','M01'])
def test_no_goal_means_no_preference_inferred_from_context_or_outfit(case):
    result=e.evaluate_frozen(case)
    assert all(x['status']=='not_requested' and x['goal'] is None for x in result['qualified_fashion_interpretations'])
    assert not result['conditional_suggestions']['garment_changes']


@pytest.mark.parametrize('case',['A01','M01'])
def test_repeated_or_varied_colours_alone_cannot_establish_harmony_or_tension(case):
    result=e.evaluate_frozen(case,[goal(case,'palette_goal_cohesion','coordination')])
    a=assessment(result,'palette_goal_cohesion')
    assert a['status']=='unresolved' and 'do not establish palette cohesion' in a['explanation']


@pytest.mark.parametrize('members,status',[
    (['A01-g2','A01-g4'],'plausibly_supports_stated_goal'),
    (['A01-g1','A01-g2'],'possible_tension_with_stated_goal')])
def test_explicit_named_repetition_is_only_relationship_goal_alignment(members,status):
    result=e.evaluate_frozen('A01',[goal('A01','palette_goal_cohesion','coordination',colour='navy',members=members)])
    a=assessment(result,'palette_goal_cohesion')
    assert a['status']==status and 'does not establish overall harmony' in a['explanation']
    assert not result['conditional_suggestions']['garment_changes']


def test_mixed_styles_are_not_automatically_bad_and_intention_is_explicit():
    continuous=e.evaluate_frozen('M01',[goal('M01','style_goal_relationship','continuity')])
    contrast=e.evaluate_frozen('M01',[goal('M01','style_goal_relationship','intentional_contrast')])
    assert assessment(continuous,'style_goal_relationship')['status']=='unresolved'
    assert assessment(contrast,'style_goal_relationship')['status']=='plausibly_supports_stated_goal'
    assert assessment(e.evaluate_frozen('M01'),'style_goal_relationship')['status']=='not_requested'


def test_sporty_internal_support_does_not_erase_smart_casual_conflict():
    result=e.evaluate_frozen('R01',[goal('R01','style_goal_relationship','continuity')])
    assert assessment(result,'style_goal_relationship')['status']=='plausibly_supports_stated_goal'
    assert result['independent_requirement_outcomes'][0]['disposition']=='supported_conflict'
    assert result['contextual_assessment']['outcomes']==result['independent_requirement_outcomes']
    assert not result['contextual_assessment']['venue_suitability_verified']
    tips=result['conditional_suggestions']['procedural_guidance']
    assert tips[0]['kind']=='check_explicit_requirements' and tips[0]['publication'] is False


def test_u01_uncertain_values_and_lower_pattern_cannot_move_to_upper():
    result=e.evaluate_frozen('U01',e.sources()['hypothetical_goal_overlays']['U01'])
    assert result['confirmed_garment_facts']['item2.pattern']['value']==['plain']
    assert 'item1.pattern' not in result['confirmed_garment_facts']
    assert 'item2.colours' not in result['confirmed_garment_facts']
    assert result['unconfirmed_source_details']['item1.pattern']['value']==['striped','checked']
    assert result['unconfirmed_source_details']['item2.colours']['value']==['blue','grey']
    assert all(x['status']=='unresolved' for x in result['qualified_fashion_interpretations'])
    assert not result['recorded_layers']


@pytest.mark.parametrize('case',['A01','U01','M01'])
def test_context_is_unverified_without_existing_requirement_comparison(case):
    context=e.evaluate_frozen(case)['contextual_assessment']
    assert context['status']=='context_unverified' and not context['venue_suitability_verified']


def test_layer_order_is_retained_not_inferred():
    a=e.evaluate_frozen('A01');r=e.evaluate_frozen('R01')
    assert a['recorded_layers']['layer1']['value']==dict(over='A01-g4',under='A01-g1')
    assert not r['recorded_layers']


@pytest.mark.parametrize('case',['DEV-PRACTICE-01','DEV-PRACTICE-02','DEV-PRACTICE-03','DEV-PRACTICE-04'])
def test_practice_descriptions_never_become_confirmed_facts_or_rule_authority(case):
    result=e.evaluate_practice(case)
    assert not result['confirmed_garment_facts'] and not result['recorded_layers']
    assert result['evidence_class']=='AI_generated_unconfirmed_practice_descriptions'
    assert result['contextual_assessment']['status']=='context_unverified'
    assert all(x['status'] in ('unresolved','not_requested') for x in result['qualified_fashion_interpretations'])
    assert len(result['simulated_perspectives'])==2 and not result['simulated_opinions_used_as_rule_authority']
    assert not result['conditional_suggestions']['garment_changes']
    assert result['human_validation_credit']==0 and not result['image_integrity_verified']


@pytest.mark.parametrize('change',[
    dict(actual_human_reviewer=True),dict(human_validation_status='PASSED'),dict(human_reviewer_enrollment='fabricated')])
def test_simulated_header_cannot_claim_human_authority(monkeypatch,change):
    bank=e.sources();name='SIMULATED_REVIEWER_SIM_A.json'
    header=json.loads(bank['files'][name]['raw_utf8']);header.update(change)
    bank['files'][name]['raw_utf8']=json.dumps(header)
    monkeypatch.setattr(e,'sources',lambda:bank)
    with pytest.raises(ValueError,match='human validation authority'):e.evaluate_practice('DEV-PRACTICE-01')


@pytest.mark.parametrize('change',[
    dict(actual_human_reviewer=True),dict(independently_submitted=True),dict(human_validation_count_credit=1)])
def test_simulated_row_cannot_claim_human_authority(monkeypatch,change):
    bank=e.sources();name='SIMULATED_REVIEWER_SIM_A.json'
    header=json.loads(bank['files'][name]['raw_utf8']);header['reviewed_cases'][0].update(change)
    bank['files'][name]['raw_utf8']=json.dumps(header)
    monkeypatch.setattr(e,'sources',lambda:bank)
    with pytest.raises(ValueError,match='human validation authority'):e.evaluate_practice('DEV-PRACTICE-01')


def test_source_tamper_rejected_and_wrong_image_not_accepted(tmp_path,monkeypatch):
    bad=tmp_path/'bad.png';bad.write_bytes(b'not the verified image')
    with pytest.raises(ValueError,match='hash mismatch'):e.evaluate_practice('DEV-PRACTICE-01',image_path=bad)
    bank=e.sources();bank['files']['CARD_PALETTE_v0.1.0.txt']['raw_utf8']+='altered'
    path=tmp_path/'bad.json';path.write_text(json.dumps(bank),encoding='utf-8')
    monkeypatch.setattr(e,'BANK',path)
    with pytest.raises(ValueError,match='source snapshot changed'):e.evaluate_frozen('A01')


@pytest.mark.parametrize('fault',['text','scope','origin','modifier'])
def test_explicit_goal_integrity_and_meaningful_modifiers(fault):
    g=goal('A01','style_goal_relationship','continuity').model_dump(mode='json')
    if fault=='text':g['source_text']='I need waterproof clothing, not a style judgment.'
    if fault=='scope':g['scope']=['foreign-g1','foreign-g2']
    if fault=='origin':g['origin']='authentic_user'
    if fault=='modifier':g['unresolved_modifiers']=['waterproof']
    if fault=='modifier':
        assert assessment(e.evaluate_frozen('A01',[g]),'style_goal_relationship')['status']=='unresolved'
    else:
        with pytest.raises(ValueError):e.evaluate_frozen('A01',[g])


@pytest.mark.parametrize('mode',['production','real_user'])
def test_no_production_or_authentic_intake_path(mode):
    with pytest.raises(ValueError):e.evaluate_frozen('A01',mode=mode)
    with pytest.raises(ValueError):e.evaluate_practice('DEV-PRACTICE-01',mode=mode)


def test_duplicate_goals_refused_and_output_does_not_mutate_historical_sources():
    g=goal('A01','style_goal_relationship','continuity')
    with pytest.raises(ValueError,match='duplicate criterion'):e.evaluate_frozen('A01',[g,g])
    before=deepcopy(e.foundation.concise_feedback('A01'))
    result=e.evaluate_frozen('A01',[g]);result['factual_review']['grounded_feedback']['statements'].clear()
    assert e.foundation.concise_feedback('A01')==before
