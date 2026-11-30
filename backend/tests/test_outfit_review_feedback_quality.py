"""Small E6 development bank. No independent human accuracy claim or new engine."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import urllib.request

import pytest

from app.development.outfit_review_pilot.quick_feedback import feedback
from app.development.outfit_review_pilot.store import engine
from tests.test_outfit_review_quick_feedback import example,control_case,section

BANK=json.loads((Path(__file__).parent/'fixtures/outfit_review_e6_cases.json').read_text(encoding='utf-8'))['cases']


def prepared(row,bound=True):
    if row['source']=='existing_exposed_volleyball':case=example()
    elif row['source']=='retained_R01_frozen_control':case=control_case()
    else:
        case=engine().blank_example('REAL-DEV-01')
        case.update(source_class='synthetic_development_control',actual_goal_text=row['goal'],occasion_text=row['occasion'],
            human_confirmation_reference='Authored synthetic test facts; not an actual person or photograph')
        for id,category,role,colours,style in row['garments']:
            fact=lambda value:deepcopy(value) if isinstance(value,dict) else dict(state='observed',values=value)
            case['garments'].append(dict(id=id,category=category,role=role,colours=fact(colours),style=fact(style),pattern=fact(['plain'])))
        for criterion,direction in [('palette_goal_cohesion','coordination'),('style_goal_relationship',row['style_goal'])]:
            case['goals'].append(dict(criterion=criterion,direction=direction,scope=[g['id'] for g in case['garments']],source_text=row['goal'],
                source_ref='Authored synthetic development goal; never an actual wearer statement',origin='wearer_explicit_offline_declaration'))
    options={}
    if row.get('physical_use'):
        options=dict(occasion_use='informal_physical_activity')
        if bound:options['occasion_use_source']=case['occasion_text']
    return case,options,('R01' if row['source']=='retained_R01_frozen_control' else None)


def evaluate(row):
    case,options,control=prepared(row);_,candidate=engine().assess_real(case)
    return feedback(case,candidate,options,independent_fixture=control)


@pytest.fixture(autouse=True)
def cpu_only(monkeypatch):
    def no(*args,**kwargs):raise AssertionError('E6 cannot invoke models or external services')
    monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(urllib.request,'urlopen',no)


@pytest.mark.parametrize('row',BANK,ids=[r['id'] for r in BANK])
def test_diverse_cases_keep_facts_goals_limits_and_expected_abstention(row):
    result=evaluate(row)
    assert section(result,'style')['status']==row['expected_style']
    assert section(result,'occasion')['status']==row['expected_context']
    assert not result['human_validated'] and result['human_validation_credit']==0 and result['scores'] is None
    assert result==evaluate(row)
    if not row.get('physical_use'):
        assert 'sports/physical use' not in section(result,'occasion')['text']
        assert 'informal physical activity' not in section(result,'occasion')['text']
    assert 'replace the' not in '\n'.join(s['text'] for s in result['sections'])
    for relation in result['relationships']:
        assert all(p['state']=='confirmed' for p in relation['premises'].values())
        assert set(relation['garment_ids'])=={g for p in relation['premises'].values() for g in p['garment_ids']}


@pytest.mark.parametrize('occasion',['A wedding reception','A workplace interview','Watching a tournament','A seminar presentation','A date at a restaurant'])
def test_unrelated_occasions_never_receive_the_generic_sports_prompt(occasion):
    case=example();case['occasion_text']=occasion;_,candidate=engine().assess_real(case)
    result=feedback(case,candidate)
    assert section(result,'occasion')['status']=='context_unverified'
    text=section(result,'occasion')['text']
    assert occasion in text and 'sports' not in text and 'physical' not in text
    assert 'requirements' in text


def test_stale_or_missing_activity_annotation_fails_closed():
    case=example();_,candidate=engine().assess_real(case)
    with pytest.raises(ValueError,match='occasion text'):feedback(case,candidate,dict(occasion_use='informal_physical_activity'))
    options=dict(occasion_use='informal_physical_activity',occasion_use_source=case['occasion_text'])
    case['occasion_text']='A wedding reception';_,candidate=engine().assess_real(case)
    with pytest.raises(ValueError,match='occasion text'):feedback(case,candidate,options)


def test_style_tension_is_goal_specific_and_adds_clarification_not_a_replacement():
    row=next(r for r in BANK if r['id']=='continuity_tension');result=evaluate(row)
    assert section(result,'style')['status']=='possible_goal_tension'
    assert 'continuity goal' in section(result,'improvements')['text']
    assert 'No specific replacement' in section(result,'improvements')['text']
    row=next(r for r in BANK if r['id']=='intentional_mix')
    assert section(evaluate(row),'style')['status']=='provisional'


def test_same_palette_with_explicit_difference_goal_gets_no_automatic_praise():
    case=example()
    for g in case['garments']:g['colours']['values']=['black']
    _,candidate=engine().assess_real(case)
    result=feedback(case,candidate,dict(intentional_colour_difference=True,footwear_outside_review=True))
    assert section(result,'colour')['status']=='possible_goal_tension'
    assert 'colour difference' in section(result,'improvements')['text']
    assert 'may support your coordination goal' not in section(result,'colour')['text']


def test_unresolved_goal_modifiers_remain_unresolved_not_a_fashion_tension():
    case=example()
    for g in case['garments']:g['colours']['values']=['black']
    case['garments'][1]['style']['values']=['classic']
    for goal in case['goals']:goal['unresolved_modifiers']=['Unresolved synthetic modifier']
    _,candidate=engine().assess_real(case)
    result=feedback(case,candidate,dict(intentional_colour_difference=True,footwear_outside_review=True))
    assert section(result,'colour')['status']==section(result,'style')['status']=='unresolved'
    assert 'No specific clothing change' in section(result,'improvements')['text']
