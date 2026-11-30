"""E4 test doubles in tmp_path only: none are genuine pilot people or outfits."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_real_pilot as p


@pytest.fixture(autouse=True)
def no_workers_or_network(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('No model, network or native worker in E4')
    monkeypatch.setattr(subprocess,'Popen',forbidden);monkeypatch.setattr(urllib.request,'urlopen',forbidden)


@pytest.fixture
def pilot(tmp_path):
    form=tmp_path/'mock_form.txt';form.write_text('E2 unit-test stand-in only: PART A then PART B',encoding='utf-8')
    return p.Pilot.create(tmp_path/'pilot',form)


def example(tmp_path,id='REAL-DEV-01'):
    statement=tmp_path/(id+'.txt')
    statement.write_text('UNIT TEST DOUBLE ONLY. I want continuity of saved styles. Confirmed test declarations, not a genuine human submission.',encoding='utf-8')
    record=p.blank_example(id)
    record.update(operator_checked_real_source=True,wearer_ref='UNIT_WEARER',
        source=dict(kind='independently_verified_information',file=str(statement),consent_granted=True,
            permission_reference='unit-test permission stand-in',verified_by='UNIT_VERIFIER',verification_reference='unit-test verifier stand-in'),
        wearer_statement_file=str(statement),human_confirmation_reference='unit-test confirmation stand-in',wearer_confirmed_goal_annotations=True,
        actual_goal_text='I want continuity of saved styles.',occasion_text='Unit-test library scenario',known_requirements=['Unit-test requirement, not a compiled policy result'],
        goals=[dict(criterion='style_goal_relationship',direction='continuity',scope=['g1','g2'],
            source_text='I want continuity of saved styles.',source_ref='unit-test wearer statement',origin='wearer_explicit_offline_declaration')])
    for id,category,role,colour in [('g1','shirt','upper','white'),('g2','trousers','lower','navy')]:
        record['garments'].append(dict(id=id,category=category,role=role,colours=dict(state='observed',values=[colour]),
            pattern=dict(state='observed',values=['plain']),style=dict(state='observed',values=['classic'])))
    return record


def reviewers(pilot):
    for n in (1,2):pilot.reviewer(dict(reviewer_id='R'+str(n),person_ref='UNIT_PERSON_'+str(n),actual_human=True,
        consent_to_review=True,source_reference='unit-test declared participant, not a real person'))


def part_a(pilot,rid='R1',id='REAL-DEV-01',style='supports'):
    form=pilot.form(id,rid,'A');form.update(independently_completed=True,authorship_statement='Unit-test submission double only',seen_system_outputs=False)
    form['answers']=dict(facts=dict(source_binding='correct',visual_facts='unassessable',reason='Test source binding'),
        palette=dict(judgment='unresolved',reason='No colour goal in test'),style=dict(judgment=style,reason='Test saved labels'),
        context=dict(judgment='unresolved',reason='No verified context policy'),preference=dict(judgment='mixed',reason='Test preference separate'),
        change=dict(judgment='no_change_needed',reason='No tested action'),missing_evidence='Test venue rules',factual_issues=[])
    return form


def prepared(pilot,tmp_path):
    pilot.example(example(tmp_path));reviewers(pilot)
    for rid in ('R1','R2'):pilot.submit('A',part_a(pilot,rid,style='supports' if rid=='R1' else 'possible_tension'))


def b_answers(choice='tie'):
    return dict(more_useful=choice,support=dict(X='supported',Y='supported'),clarity=dict(X='clear',Y='clear'),
        specificity=dict(X='specific',Y='specific'),repetition=dict(X='concise',Y='concise'),
        suggestion_assessment='no_change_needed',reason='Unit-test response double, not a measured human judgment',factual_issues=[])


def test_empty_workflow_does_not_claim_examples_reviewers_or_validation(pilot):
    status=pilot.status()
    assert status['examples']==status['enrolled_reviewer_declarations']==status['part_a_submissions']==0
    assert not status['comparisons'] and not status['human_validation_passed'] and not status['data_collection_complete']
    assert status['missing_inputs']==dict(real_examples=4,reviewer_declarations=2,part_a_submissions=8,part_b_submissions=8)
    assert len(list((pilot.root/'templates').glob('REAL-DEV-*.json')))==4


def test_exact_real_goal_identity_evidence_and_e3_behavior(pilot,tmp_path):
    value=example(tmp_path);row=pilot.example(value)
    assert row==pilot.example(value)
    prepared(pilot,tmp_path);result=pilot.release('REAL-DEV-01')['data']
    candidate=result['candidate'];judgment=next(j for j in candidate['interpretations'] if j['criterion_id']=='style_goal_relationship')
    assert judgment['goal']['source_text']==value['goals'][0]['source_text']
    assert judgment['goal']['origin']=='wearer_explicit_offline_declaration'
    assert judgment['garment_ids']==['g1','g2'] and judgment['status']=='plausibly_supports_stated_goal'
    assert judgment['premises']['item1.style']['garment_ids']==['g1']
    assert candidate['evidence_class'].startswith('real_development_') and 'simulation_only' not in candidate
    assert candidate['context_status']=='context_unverified' and candidate['known_requirements']==value['known_requirements']
    assert candidate['garment_changes']==[] and candidate['scores'] is None and not candidate['criteria_human_validated']
    assert 'not historical D2' in result['baseline']['renderer']


@pytest.mark.parametrize('patch',[dict(source_class='AI_SIMULATED'),dict(simulation_only=True),dict(actual_human_reviewer=False)])
def test_synthetic_metadata_cannot_be_promoted(pilot,tmp_path,patch):
    value=example(tmp_path);value.update(patch)
    with pytest.raises(ValueError):pilot.example(value)
    assert pilot.status()['examples']==0


def test_known_practice_asset_hash_is_rejected_even_with_false_real_flags(pilot,tmp_path,monkeypatch):
    value=example(tmp_path);hash=p.sha256(Path(value['source']['file']).read_bytes()).hexdigest()
    bank=p.e3.sources();sheets=json.loads(bank['files']['CASE_FACT_SHEETS.json']['raw_utf8']);sheets['cases'][0]['image_sha256']=hash
    bank['files']['CASE_FACT_SHEETS.json']['raw_utf8']=json.dumps(sheets)
    monkeypatch.setattr(p.e3,'sources',lambda:bank)
    with pytest.raises(ValueError,match='Known synthetic'):pilot.example(value)


@pytest.mark.parametrize('fault',['consent','source_real','goal_text','goal_scope','duplicate_item','independent_verifier'])
def test_incomplete_or_mismatched_real_declarations_are_not_accepted(pilot,tmp_path,fault):
    value=example(tmp_path)
    if fault=='consent':value['source']['consent_granted']=False
    if fault=='source_real':value['operator_checked_real_source']=None
    if fault=='goal_text':value['goals'][0]['source_text']='Invented preference not in source'
    if fault=='goal_scope':value['goals'][0]['scope']=['foreign1','foreign2']
    if fault=='duplicate_item':value['garments'][1]['id']='g1'
    if fault=='independent_verifier':value['source']['verified_by']=value['wearer_ref']
    with pytest.raises(ValueError):pilot.example(value)
    assert pilot.status()['examples']==0


def test_reviewers_must_be_two_declared_distinct_people(pilot):
    pilot.reviewer(dict(reviewer_id='R1',person_ref='ONE_PERSON',actual_human=True,consent_to_review=True,source_reference='test'))
    with pytest.raises(ValueError,match='two independent'):pilot.reviewer(dict(reviewer_id='R2',person_ref='ONE_PERSON',actual_human=True,consent_to_review=True,source_reference='test'))
    with pytest.raises(ValueError):pilot.reviewer(dict(reviewer_id='SIM_A',person_ref='OTHER',actual_human=True,consent_to_review=True,source_reference='test'))


def test_part_a_before_outputs_and_part_b_afterwards(pilot,tmp_path):
    pilot.example(example(tmp_path));reviewers(pilot)
    with pytest.raises(ValueError,match='incomplete'):pilot.form('REAL-DEV-01','R1','B')
    pilot.submit('A',part_a(pilot))
    with pytest.raises(ValueError,match='incomplete'):pilot.release('REAL-DEV-01')
    assert pilot.status()['released_outputs']==0
    pilot.submit('A',part_a(pilot,'R2'));output=pilot.release('REAL-DEV-01')
    assert output==pilot.release('REAL-DEV-01')
    with pytest.raises(ValueError,match='before system outputs'):pilot.submit('A',part_a(pilot))
    form=pilot.form('REAL-DEV-01','R1','B');form.update(independently_completed=True,authorship_statement='Unit-test B')
    form['answers']=b_answers()
    pilot.submit('B',form)
    status=pilot.status();assert status['part_b_submissions']==1 and not status['human_validation_passed']


@pytest.mark.parametrize('change',[dict(actual_human=False),dict(independently_completed=False),dict(submission_kind='AI_SIMULATED'),dict(seen_system_outputs=True)])
def test_no_simulated_proxy_or_exposed_part_a(pilot,tmp_path,change):
    pilot.example(example(tmp_path));reviewers(pilot);form=part_a(pilot);form.update(change)
    with pytest.raises(ValueError):pilot.submit('A',form)


def test_comparison_preserves_disagreement_taste_and_exact_display_mapping(pilot,tmp_path):
    prepared(pilot,tmp_path);output=pilot.release('REAL-DEV-01')['data']
    orders=output['display_order_operator_only'];assert orders['R1']['X']!=orders['R2']['X']
    status=pilot.status();a,b=status['comparisons']
    assert a['style']['categorical_match'] and not b['style']['categorical_match']
    assert a['personal_preference']['judgment']==b['personal_preference']['judgment']=='mixed'
    assert not b['reported_factual_issues'] and 'not automatically' in b['style']['meaning']
    form=pilot.form('REAL-DEV-01','R1','B');form.update(independently_completed=True,authorship_statement='Unit-test B')
    label=next(k for k,v in orders['R1'].items() if v=='E3')
    form['answers']=b_answers(label)
    pilot.submit('B',form)
    assert pilot.status()['comparisons'][0]['part_b']['preferred_output']=='E3'


def test_source_change_stale_submission_and_record_conflicts_are_rejected(pilot,tmp_path):
    row=pilot.example(example(tmp_path));reviewers(pilot)
    form=part_a(pilot);form['example_sha256']='0'*64
    with pytest.raises(ValueError,match='revision'):pilot.submit('A',form)
    original=part_a(pilot);pilot.submit('A',original)
    changed=deepcopy(original);changed['answers']['style']['reason']='Different answer'
    with pytest.raises(ValueError,match='Immutable'):pilot.submit('A',changed)
    source=pilot.root/row['data']['captured_source']['local_reference'];source.write_bytes(b'changed')
    with pytest.raises(ValueError,match='Changed captured'):pilot.release('REAL-DEV-01')


def test_unknown_values_stay_unknown_and_layer_cycles_are_rejected(pilot,tmp_path):
    value=example(tmp_path);value['garments'][1]['style']=dict(state='uncertain',values=['classic','casual'])
    pilot.example(value);reviewers(pilot)
    for rid in ('R1','R2'):pilot.submit('A',part_a(pilot,rid))
    output=pilot.release('REAL-DEV-01')['data']['candidate']
    assert output['unconfirmed_details']['item2.style']['value']==['classic','casual']
    assert 'item2.style' not in output['confirmed_facts']
    assert next(j['status'] for j in output['interpretations'] if j['criterion_id']=='style_goal_relationship')=='unresolved'
    value=example(tmp_path,'REAL-DEV-02');value['layers']=[dict(over='g1',under='g2',wearer_confirmed=True,source_reference='test'),dict(over='g2',under='g1',wearer_confirmed=True,source_reference='test')]
    with pytest.raises(ValueError,match='Cyclic'):pilot.example(value)


def test_pilot_cannot_write_into_the_application_checkout(tmp_path):
    with pytest.raises(ValueError,match='outside'):p.Pilot.create(p.REPO/'storage/do-not-create',tmp_path/'unused')
    assert not (p.REPO/'storage/do-not-create').exists()


def test_missing_actual_goal_can_be_collected_but_cannot_release_outputs(pilot,tmp_path):
    value=example(tmp_path);value['actual_goal_text']=None;value['goals']=[]
    pilot.example(value);reviewers(pilot)
    for rid in ('R1','R2'):pilot.submit('A',part_a(pilot,rid))
    assert pilot.status()['examples_missing_actual_goal']==['REAL-DEV-01']
    with pytest.raises(ValueError,match='goal is still missing'):pilot.release('REAL-DEV-01')
    assert not pilot.status()['data_collection_complete']


def test_part_b_stale_output_and_missing_quality_answers_remain_incomplete(pilot,tmp_path):
    prepared(pilot,tmp_path);pilot.release('REAL-DEV-01')
    form=pilot.form('REAL-DEV-01','R1','B');form.update(independently_completed=True,authorship_statement='Unit test only')
    form['answers']=b_answers();form['output_sha256']='0'*64
    with pytest.raises(ValueError,match='different outputs'):pilot.submit('B',form)
    form=pilot.form('REAL-DEV-01','R1','B');form.update(independently_completed=True,authorship_statement='Unit test only')
    form['answers']=b_answers();form['answers']['clarity']['X']=None
    with pytest.raises(ValueError,match='Incomplete Part B'):pilot.submit('B',form)
    assert pilot.status()['part_b_submissions']==0


def test_changed_anonymized_packet_is_not_silently_overwritten(pilot,tmp_path):
    prepared(pilot,tmp_path);pilot.release('REAL-DEV-01')
    packet=pilot.root/'reviewer_packets/REAL-DEV-01--R1.txt'
    packet.write_text('UNIT TEST deliberately altered packet',encoding='utf-8')
    with pytest.raises(ValueError,match='Changed reviewer output packet'):pilot.release('REAL-DEV-01')
    assert packet.read_text(encoding='utf-8')=='UNIT TEST deliberately altered packet'


def test_unannotated_goal_cannot_silently_become_not_requested(pilot,tmp_path):
    value=example(tmp_path);value['goals']=[];value['wearer_confirmed_goal_annotations']=None
    pilot.example(value);reviewers(pilot)
    for rid in ('R1','R2'):pilot.submit('A',part_a(pilot,rid))
    assert pilot.status()['examples_pending_goal_annotation']==['REAL-DEV-01']
    with pytest.raises(ValueError,match='still unconfirmed'):pilot.release('REAL-DEV-01')
