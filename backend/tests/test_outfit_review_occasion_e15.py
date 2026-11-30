"""Eight declared synthetic controls, never real wearer/fashion validation."""
from copy import deepcopy
from pathlib import Path
import json
import socket
import sqlite3
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import outfit_review_occasion_preview as preview
from app.development.outfit_review_pilot import occasion_view

FIXTURES = Path(__file__).parent / 'fixtures/outfit_review_occasion_e15.json'


def controls():
    return json.loads(FIXTURES.read_text(encoding='utf-8'))


def assess_control(id, *, rows=None, case_changes=None):
    """Use the exact existing projection/comparator; expected hypotheses unused."""
    fixture = controls()
    assert fixture['synthetic'] and not fixture['genuine_wearer_submission'] and not fixture['independent_human_validation']
    definition = deepcopy(next(c for c in fixture['cases'] if c['id'] == id))
    definition.update(case_changes or {})
    rows = deepcopy(fixture['outfits'][definition['outfit']] if rows is None else rows)
    scenario = {k: definition[k] for k in ('id', 'goal', 'occasion', 'known_requirements')}
    typed = preview.ScenarioAnnotation(scenario_sha256=preview.e6.digest(scenario),
        source='checked_developer_synthetic_scenario_annotation', operator_checked_complete=True,
        setting_style=definition['setting_style'], dress_code=definition['dress_code'],
        unresolved_requirements=tuple(definition['unresolved_requirements']))
    manifest = {'visual_descriptions_as_test_fixture_not_owner_confirmations': rows}
    case, candidate, refs = preview.project(manifest, scenario, typed)
    assessment = preview.assess_inventory(case, candidate, rows, scenario, typed,
        manifest_sha=preview.e6.digest(manifest), annotation_payload=typed.model_dump(mode='json'))
    return dict(version=occasion_view.VERSION, presentation=occasion_view.presentation(assessment), assessment=assessment)


@pytest.fixture(autouse=True)
def no_external_execution(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('E15 is CPU-only; no worker, model, network or database')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(sqlite3, 'connect', forbidden)


@pytest.mark.parametrize('id', list('ABCDEFGH'))
def test_eight_source_grounded_development_hypotheses(id):
    expected = next(c['hypothesis'] for c in controls()['cases'] if c['id'] == id)
    result = assess_control(id)['assessment']
    assert result['styling_assessment'] == expected['status']
    assert result['appearance_comparison']['truth'] is expected['truth']
    assert [s['garment_id'] for s in result['suggestions']] == expected['suggestion_garments']
    assert result['overall_suitability_verdict'] is None and result['scores'] is None
    assert result['synthetic'] and not result['genuine_wearer_submission']
    assert not result['independent_human_validation'] and not result['production_activation']
    assert result['image_sha256'] is None  # No new photo or image evidence invented.
    assert all(ref['origin'] == 'developer_declared_synthetic_fixture_not_owner_or_model'
               for ref in result['fixture_references'].values())


def test_same_garments_different_declared_requirements():
    a, b = (assess_control(id)['assessment'] for id in 'AB')
    assert a['inventory'] == b['inventory'] and a['inventory_sha256'] == b['inventory_sha256']
    assert a['appearance_comparison']['truth'] is True and b['appearance_comparison']['truth'] is False
    assert a['typed_occasion']['dress_code'] is None
    renamed = assess_control('B', case_changes={'occasion': 'Casual café meetup'})['assessment']
    assert renamed['styling_assessment'] == b['styling_assessment']  # Name is not policy.


def test_unknown_code_and_mixed_styles_do_not_become_a_refusal_or_inferred_code():
    for id in 'CE':
        result = assess_control(id)['assessment']
        assert result['typed_occasion']['dress_code'] is None
        assert result['appearance_comparison']['target_style'] is None
        assert result['appearance_comparison']['truth'] is None and result['suggestions'] == []
    rows = controls()['outfits']['mixed']
    for row in rows:
        row['style'] = 'casual'
    explicit_goal = assess_control('E', rows=rows, case_changes={'setting_style': 'casual'})['assessment']
    assert explicit_goal['styling_assessment'] == 'plausible_declared_context_style'
    assert explicit_goal['typed_occasion']['dress_code'] is None


def test_partial_match_keeps_conflict_and_suggestion_targets_mismatching_lower():
    result = assess_control('F')['assessment']
    assert result['inventory'][0]['style']['values'] == ['smart_casual']
    assert result['appearance_comparison']['entry']['quantifier'] == 'all_present'
    assert result['appearance_comparison']['truth'] is False
    suggestion, = result['suggestions']
    assert suggestion['garment_id'] == 'lower2' and suggestion['source_evidence'] == ['item2.style']
    assert suggestion['requirement_style'] == 'smart_casual'
    assert not suggestion['owned_alternative'] and not suggestion['guarantee'] and not suggestion['purchase_recommendation']
    assert suggestion['verified_alternative'] is None


def test_unknown_is_not_false_and_known_conflict_survives_partial_unknowns():
    unknown = assess_control('G')['assessment']
    assert unknown['appearance_comparison']['truth'] is None and unknown['suggestions'] == []
    rows = controls()['outfits']['partial']
    rows[2]['style'] = 'unknown'
    partial = assess_control('F', rows=rows)['assessment']
    assert partial['appearance_comparison']['truth'] is False
    assert partial['inventory'][2]['style'] == {'state': 'unknown', 'values': []}
    assert partial['suggestions'][0]['garment_id'] == 'lower2'


def test_style_uncertainty_and_unresolved_requirements_never_dropped():
    rows = controls()['outfits']['partial']
    rows[1]['style'] = 'unknown'
    rows[2]['style'] = 'unknown'
    partial = assess_control('F', rows=rows)['assessment']
    assert partial['appearance_comparison']['truth'] is None and partial['suggestions'] == []
    result = assess_control('B', case_changes={'unresolved_requirements': ['Unsupported protective clothing requirement']})['assessment']
    assert result['appearance_comparison']['truth'] is False
    assert result['styling_assessment'] == 'unresolved_stated_requirements' and result['suggestions'] == []


def test_no_blanket_category_ban_and_explicit_code_has_priority():
    rows = controls()['outfits']['casual']
    for row in rows:
        row['style'] = 'smart_casual'
    result = assess_control('B', rows=rows)['assessment']
    assert result['appearance_comparison']['truth'] is True and not result['suggestions']
    assert result['inventory'][0]['category'] == 't_shirt'
    conflict = assess_control('B', case_changes={'setting_style': 'casual'})['assessment']
    assert conflict['appearance_comparison']['target_style'] == 'smart_casual'
    assert conflict['appearance_comparison']['truth'] is False


def test_e6_fallback_determinism_sources_and_fixture_preservation():
    before = FIXTURES.read_bytes()
    for id in 'ABCDEFGH':
        result = assess_control(id)
        assert result == assess_control(id)
        a = result['assessment']
        refs = a['fixture_references']
        # Reconstruct the unchanged E6 source from the exact projected source case.
        definition = next(c for c in controls()['cases'] if c['id'] == id)
        scenario = {k: definition[k] for k in ('id', 'goal', 'occasion', 'known_requirements')}
        annotation = preview.ScenarioAnnotation.model_validate_json(json.dumps(a['typed_annotation']))
        case, candidate, _ = preview.project({'visual_descriptions_as_test_fixture_not_owner_confirmations': controls()['outfits'][definition['outfit']]}, scenario, annotation)
        assert a['e6'] == preview.e6.feedback(case, candidate)
        for n, garment in enumerate(a['inventory'], 1):
            assert refs[f'item{n}.style']['garment_ids'] == [garment['id']]
            assert refs[f'item{n}.style']['value'] == garment['style']['values']
        assert a['e12_compatibility']['available'] is False
    assert FIXTURES.read_bytes() == before
