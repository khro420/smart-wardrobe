"""E5 deterministic development controls; never human accuracy measurements."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import urllib.request

import pytest

from app.development.outfit_review_pilot.quick_feedback import feedback,DEFAULT_OPTIONS,VERSION
from app.development.outfit_review_pilot.store import engine


@pytest.fixture(autouse=True)
def cpu_only(monkeypatch):
    def no(*args,**kwargs):raise AssertionError('E5 cannot execute model workers or external calls')
    monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(urllib.request,'urlopen',no)


def example():
    source=json.loads((Path(__file__).parent/'fixtures/outfit_review_e5_exposed.json').read_text(encoding='utf-8'))
    e=engine();case=e.blank_example('REAL-DEV-01')
    case.update(source_class='exposed_development_control',actual_goal_text=source['goal'],occasion_text=source['occasion'],
        garments=deepcopy(source['garments']),human_confirmation_reference=source['provenance'])
    for criterion,direction in [('palette_goal_cohesion','coordination'),('style_goal_relationship','continuity')]:
        case['goals'].append(dict(criterion=criterion,direction=direction,scope=['g1','g3'],source_text=source['goal'],
            source_ref='Exposed development control, not an independent reviewer',origin='wearer_explicit_offline_declaration'))
    return case


def render(case=None,options=None,**kwargs):
    case=deepcopy(case or example());_,candidate=engine().assess_real(case)
    if options and options.get('occasion_use')=='informal_physical_activity':
        options={**options,'occasion_use_source':case['occasion_text']}
    return feedback(case,candidate,options,**kwargs)


def section(result,id):return next(s for s in result['sections'] if s['id']==id)
def text(result):return '\n'.join(s['text'] for s in result['sections'])


def test_exposed_jersey_before_after_and_exact_fact_bound_relationships():
    case=example();baseline,candidate=engine().assess_real(case);before=deepcopy(candidate)
    result=feedback(case,candidate)
    assert candidate==before and candidate['interpretations'][0]['status']=='unresolved'
    colour=section(result,'colour')['text'];style=section(result,'style')['text']
    assert colour=='Black is shared by the jersey and the shorts. Red is also recorded in the jersey. This repetition gives the pieces a colour link that may support your coordination goal.'
    assert 'common appearance direction' in style and 'sporty' in style
    assert 'Footwear is not confirmed' in section(result,'improvements')['text']
    assert result['relationships'][0]['garment_ids']==['g1','g3']
    assert result['relationships'][0]['premises']['item1.colours']['value']==['red','black']
    assert result['relationships'][0]['premises']['item2.colours']['value']==['black']
    assert result['source_class']=='exposed_development_control'
    assert result['scores'] is None and not result['human_validated'] and result['human_validation_credit']==0
    assert render()==render() and 'graphic jersey' in baseline['text']


def test_repeated_colours_do_not_prove_attractiveness_or_new_conflict():
    result=render()
    assert section(result,'colour')['status']=='provisional'
    assert 'may support' in section(result,'colour')['text']
    assert 'not proven attractiveness' in result['limitations'][0]
    assert all(s['status']!='verified_requirement_conflict' for s in result['sections'])


def test_different_colours_are_not_automatically_a_weakness():
    case=example();case['garments'][0]['colours']['values']=['red'];case['garments'][1]['colours']['values']=['green']
    colour=section(render(case),'colour')['text']
    assert 'Different colours may still work together' in colour
    assert 'not a reason to change' in colour and 'clash' not in colour
    intentional=section(render(case,dict(intentional_colour_difference=True)),'colour')['text']
    assert 'you explicitly intend colour differences' in intentional and 'have not been measured' in intentional


def test_intentional_colour_difference_is_not_inferred_from_shared_palette():
    case=example();case['garments'][1]['colours']['values']=['red','black']
    colour=section(render(case,dict(intentional_colour_difference=True)),'colour')['text']
    assert 'do not establish a difference between the garments' in colour
    assert 'may support your coordination' not in colour


def test_intentional_mixed_styles_not_incompatibility_or_mandatory_conflict():
    case=example();case['garments'][0]['style']['values']=['classic']
    case['goals'][1]['direction']='intentional_contrast'
    result=render(case);style=section(result,'style')['text']
    assert 'explicit intentional-mixing goal' in style and 'rather than an incompatibility' in style
    assert section(result,'occasion')['status']!='verified_requirement_conflict'
    case['goals'][1]['direction']='continuity'
    assert 'can still be an intentional mix rather than a defect' in section(render(case),'style')['text']


@pytest.mark.parametrize('field',['colours','style'])
@pytest.mark.parametrize('state,values',[('unknown',[]),('uncertain',['blue','grey'])])
def test_unknown_and_alternative_values_never_become_confirmed_relationships(field,state,values):
    if field=='style' and values:values=['classic','sporty']
    case=example();case['garments'][1][field]=dict(state=state,values=values)
    result=render(case);key='item2.'+field
    assert result['unknowns'][key]['value']==values
    assert not any('g3' in r['garment_ids'] and r['kind']==field for r in result['relationships'])
    assert 'keep them Unknown' in section(result,'improvements')['text']
    if field=='colours':assert section(result,'colour')['status']=='unresolved' and 'colours differ' not in section(result,'colour')['text']


def test_multicoloured_is_not_a_named_repeated_hue():
    case=example()
    for g in case['garments']:g['colours']['values']=['multicoloured']
    result=render(case)
    assert section(result,'colour')['status']=='unresolved'
    assert not any(r['kind']=='colours' for r in result['relationships'])


def test_missing_or_ambiguous_goals_do_not_receive_an_inferred_verdict():
    case=example();case['goals']=[]
    result=render(case)
    assert section(result,'colour')['status']==section(result,'style')['status']=='not_requested'
    assert 'coordination goal' not in section(result,'colour')['text']
    with pytest.raises(ValueError,match='explicit'):render(case,dict(intentional_colour_difference=True))
    case=example();case['goals'][0]['direction']='ambiguous'
    assert section(render(case),'colour')['status']=='unresolved'


def test_context_requires_manual_annotation_and_never_invents_event_compliance():
    base=render();assert section(base,'occasion')['status']=='context_unverified'
    result=render(options=dict(occasion_use='informal_physical_activity'))
    assert section(result,'occasion')['status']=='conditional_common_use'
    assert 'plausible appearance choice' in section(result,'occasion')['text']
    assert 'physical suitability and footwear function have not been verified' in section(result,'occasion')['text']
    assert 'Footwear is not confirmed' in section(result,'improvements')['text']
    case=example();case['known_requirements']=['The invitation specifies formal clothing.']
    result=render(case,dict(occasion_use='informal_physical_activity'))
    assert section(result,'occasion')['status']=='requirements_unverified' and 'plausible appearance' not in text(result)
    assert 'Check the actual stated requirements' in section(result,'improvements')['text']


def test_unknown_clothing_scope_cannot_establish_whole_outfit_activity_suitability():
    case=example();case['garments'][1]['role']='unknown';case['garments'][1]['category']='unknown'
    result=render(case,dict(occasion_use='informal_physical_activity'))
    assert section(result,'occasion')['status']=='unresolved'
    assert 'not evidence that the outfit is unsuitable' in section(result,'occasion')['text']


@pytest.mark.parametrize('occasion',[None,'Unknown','not known'])
def test_missing_or_explicitly_unknown_occasion_is_not_silently_classified(occasion):
    case=example();case['occasion_text']=occasion
    assert section(render(case),'occasion')['status']=='not_supplied'
    with pytest.raises(ValueError,match='actual occasion'):render(case,dict(occasion_use='informal_physical_activity'))


def test_explicit_footwear_exclusion_removes_repeated_clarification_not_unknowns():
    result=render(options=dict(footwear_outside_review=True))
    assert section(result,'improvements')['text']=='No specific clothing change is justified by the available evidence.'
    assert any('Footwear is explicitly outside' in s for s in result['limitations'])
    case=example();g=deepcopy(case['garments'][1]);g.update(id='shoe1',category='footwear',role='footwear');case['garments'].append(g)
    with pytest.raises(ValueError,match='Footwear is listed'):render(case,dict(footwear_outside_review=True))


def test_no_forced_change_when_inventory_and_scope_are_complete():
    case=example();g=deepcopy(case['garments'][1]);g.update(id='shoe1',category='footwear',role='footwear');case['garments'].append(g)
    result=render(case)
    assert section(result,'improvements')['status']=='no_change_justified'
    assert section(result,'improvements')['text']=='No specific clothing change is justified by the available evidence.'
    assert 'replace' not in text(result) and result['scores'] is None


def control_case(id='R01'):
    c=engine().e3.foundation.evidence(id);case=example()
    case.update(source_class='frozen_control',actual_goal_text=c['occasion']['original_text'],occasion_text=c['occasion']['original_text'],known_requirements=['smart_casual'],goals=[],garments=[])
    for item in c['inventory']:
        g=dict(id=item['id'])
        for field in ('category','role','colours','pattern','style'):
            ref=c['references'][item['alias']+'.'+field]
            g[field]=ref['value'][0] if field in ('category','role') else dict(state='observed' if ref['state']=='confirmed' else ref['state'],values=ref['value'])
        case['garments'].append(g)
    return case


def test_existing_independently_reconstructed_conflict_takes_priority_in_frozen_control():
    before=engine().e3.foundation.select_grounded_advice('R01')
    result=render(control_case(),dict(occasion_use='informal_physical_activity'),independent_fixture='R01')
    assert section(result,'occasion')['status']=='verified_requirement_conflict'
    assert section(result,'improvements')['text']==before['text']
    assert 'smart-casual' in text(result) and 'sporty' in text(result)
    assert engine().e3.foundation.select_grounded_advice('R01')==before
    assert result['source_class']=='frozen_control' and not result['human_validated']
    case=control_case();case['garments'][0]['colours']['values']=['red']
    with pytest.raises(ValueError,match='facts changed'):render(case,independent_fixture='R01')
    with pytest.raises(ValueError,match='cannot attest'):render(independent_fixture='R01')


def test_provenance_identity_unknowns_determinism_and_no_fabricated_layers():
    case=example();case['garments'][1]['category']='jersey'
    result=render(case)
    assert 'jersey [g1]' in section(result,'colour')['text'] and 'jersey [g3]' in section(result,'colour')['text']
    for s in result['sections']:
        assert all(ref in result['source_references'] for ref in s['evidence_ids'])
        assert set(s['garment_ids'])<={'g1','g3'}
    assert 'worn over' not in text(result)
    _,candidate=engine().assess_real(case);candidate['confirmed_facts']['item2.colours']['garment_ids']=['g1']
    with pytest.raises(ValueError,match='cross-garment'):feedback(case,candidate)


@pytest.mark.parametrize('option',[{'occasion_use':'formal'}, {'intentional_colour_difference':'yes'}, {'new_rule':True}])
def test_invalid_extra_or_implicit_options_fail_closed(option):
    with pytest.raises(ValueError):render(options=option)
