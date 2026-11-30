"""Synthetic development appearance controls, never human fashion validation."""
from copy import deepcopy
from pathlib import Path
import json
import pytest
from app.application.outfit_review import review_feedback_v14 as candidate
from tests.test_outfit_review_student1_evidence import no_execution

pytestmark=pytest.mark.usefixtures('no_execution')
FIXTURES=json.loads((Path(__file__).parent/'fixtures/reviewer_comprehensive_inventories.json').read_text())['cases']


def setup(fixture,kind='general_appearance',event=None):
    inventory=deepcopy(fixture['garments']);refs={}
    for n,g in enumerate(inventory,1):
        for field in ('category','role','colours','style','pattern'):
            v=g[field];state=v['state'] if isinstance(v,dict) else 'observed' if v!='unknown' else 'unknown'
            refs[f'item{n}.{field}']=dict(state='confirmed' if state=='observed' else state,value=v['values'] if isinstance(v,dict) else [v],garment_ids=[g['id']])
    raw='Synthetic appearance control'
    request=dict(version='outfit-review-request-1.1.0',sources=dict(goal=raw,occasion='',requirements=''),
        intents=[dict(kind=kind,covered=True,source=dict(field='goal',start=0,end=len(raw),text=raw))],
        clauses=[],occasions=[dict(source=dict(field='goal',start=0,end=len(raw),text=raw),interpretation=event)] if event else [],
        unresolved=[],appearance_targets=[],fully_interpreted=True)
    assessment=dict(request=request,requirements=[],context=None)
    return assessment,inventory,refs,dict(style_goal='not_requested',palette_goal='not_requested',layers=deepcopy(fixture['layers']))


def fixture(name):return next(row for row in FIXTURES if row['id']==name)


@pytest.mark.parametrize('case',FIXTURES,ids=lambda f:f['id'])
def test_twelve_inventory_families_are_deterministic_bound_and_noninventive(case):
    args=setup(case);before=deepcopy(args);result=candidate.evaluate(*args)
    assert args==before and candidate.evaluate(*args)==result
    assert result['scores'] is None and result['source_policy']['human_validated'] is False
    known={g['id'] for g in args[1]}
    for row in result['dimensions']:
        assert set(row['garment_ids'])<=known
        for ref in row['evidence_refs']:
            assert args[2][ref]['state']=='confirmed'
            assert set(args[2][ref]['garment_ids'])<=set(row['garment_ids'])
    if case['id']=='formal_shirt_sporty_shorts':
        assert 'style contrast' in result['overall'] and 'not enough' not in result['overall']
    if case['id']=='one_piece_dress':
        assert 'one recorded garment' in result['overall']
        assert not any(row['dimension']=='layering' for row in result['dimensions'])
    if case['id']=='explicit_layers':
        layer=next(row for row in result['dimensions'] if row['dimension']=='layering')
        assert layer['garment_ids']==[case['garments'][1]['id'],case['garments'][0]['id']]


@pytest.mark.parametrize('name',['formal_shirt_trousers','smart_casual'])
def test_formal_and_smart_casual_presenters_have_reasonable_appearance(name):
    event=dict(context='academic.presentation',role='presenter',original_text='Presentation I am giving')
    result=candidate.evaluate(*setup(fixture(name),'occasion_appearance',event))
    row=next(r for r in result['dimensions'] if r['dimension']=='occasion')
    assert row['state']=='positive' and 'reasonable professional' in row['text']
    assert row['venue_compliance'] is False and 'mismatch' not in result['overall']


def test_mixed_presenter_names_both_contributions_without_claiming_code_failure():
    event=dict(context='academic.presentation',role='presenter',original_text='University presentation')
    result=candidate.evaluate(*setup(fixture('formal_shirt_sporty_shorts'),'occasion_appearance',event))
    row=next(r for r in result['dimensions'] if r['dimension']=='occasion')
    assert row['state']=='mixed' and 'shirt supports a professional' in row['text'] and 'shorts give it a more relaxed' in row['text']
    assert set(row['garment_ids'])=={g['id'] for g in fixture('formal_shirt_sporty_shorts')['garments']}
    assert 'institutional dress code' in row['text']


def test_cafe_does_not_make_casual_labels_mandatory():
    event=dict(context='social.cafe_meetup',role='unspecified',original_text='Meeting friends at a cafe')
    result=candidate.evaluate(*setup(fixture('formal_shirt_sporty_shorts'),'occasion_appearance',event))
    row=next(r for r in result['dimensions'] if r['dimension']=='occasion')
    assert row['state']=='context_dependent' and 'does not by itself require' in row['text']
    assert 'mismatch' not in result['overall']


def test_spectators_are_not_treated_as_players():
    event=dict(context='review.athletic_activity',activity_class='athletic_activity',role='spectator',original_text='Watching volleyball')
    result=candidate.evaluate(*setup(fixture('formal_shirt_trousers'),'occasion_appearance',event))
    row=next(r for r in result['dimensions'] if r['dimension']=='occasion')
    assert 'watching rather than playing' in row['text'] and row['state']=='context_dependent'


@pytest.mark.parametrize('kind,dimension',[('colour_coordination','colour'),('style_relationship','style'),('pattern_relationship','pattern')])
def test_explicit_axis_does_not_require_unrelated_attributes(kind,dimension):
    args=setup(fixture('formal_shirt_trousers'),kind)
    result=candidate.evaluate(*args)
    assert {r['dimension'] for r in result['dimensions']}=={dimension}
    assert not result['clarifications']


def test_unknown_layers_cannot_be_inferred_from_categories():
    args=setup(fixture('formal_shirt_trousers'),'layering_relationship')
    result=candidate.evaluate(*args);row=next(r for r in result['dimensions'] if r['dimension']=='layering')
    assert row['state']=='unresolved' and row['garment_ids']==[]


def test_existing_casual_direction_is_not_overwritten_by_generic_praise():
    args=setup(fixture('formal_shirt_trousers'),'style_transformation')
    request=args[0]['request'];request['intents'].append(dict(kind='improvement',covered=True,source=request['intents'][0]['source']))
    request['appearance_targets']=[dict(style='casual',direction='more',source=request['intents'][0]['source'])]
    result=candidate.evaluate(*args)
    assert 'more casual direction' in result['overall'] and 'coordinated appearance' not in result['overall']
    assert {r['dimension'] for r in result['dimensions']}=={'style','appearance_target'}


def test_mixed_relative_casual_goal_does_not_become_an_unspecified_style_choice():
    args=setup(fixture('formal_shirt_sporty_shorts'),'style_transformation')
    request=args[0]['request'];request['intents'].append(dict(kind='improvement',covered=True,source=request['intents'][0]['source']))
    request['appearance_targets']=[dict(style='casual',direction='more',source=request['intents'][0]['source'])]
    result=candidate.evaluate(*args)
    assert 'more casual direction' in result['overall']
    assert 'decide whether to keep the formal direction' not in result['improvement']


def test_explicit_formal_goal_has_a_specific_hypothetical_action():
    args=setup(fixture('formal_shirt_sporty_shorts'),'style_transformation')
    args[0]['request']['appearance_targets']=[dict(style='formal',direction='more',source=args[0]['request']['intents'][0]['source'])]
    result=candidate.evaluate(*args)
    assert 'Keep the formal shirt' in result['improvement'] and 'sporty shorts' in result['improvement']
    assert result['advice'][0]['verified_alternative'] is False


def test_unresolved_mandatory_material_survives_positive_appearance():
    args=setup(fixture('formal_shirt_trousers'))
    args[0]['requirements']=[dict(optional=False,truth=None,reason='unsupported_criteria',predicates=[dict(attribute='material',values=['cotton'])],identity_sha256='a'*64,evidence_refs=[],source=dict(field='goal',start=0,end=26,text='Synthetic appearance control'),quantifier='exists',text='Cotton cannot be verified')]
    result=candidate.evaluate(*args)
    assert 'partial' in result['overall'] and result['clarifications']
    assert 'garment label' in result['improvement']
