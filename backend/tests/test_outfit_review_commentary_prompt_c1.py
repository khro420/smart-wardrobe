"""CPU-only prompt/source controls. Scripted text is never a real-model result."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json,sys
import pytest
from jsonschema import Draft202012Validator

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import outfit_review_commentary_prompt_c1 as c


@pytest.fixture(autouse=True)
def forbid_execution(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('No model, process, template or network execution in C1 preparation')
    monkeypatch.setattr(c.adapter.subprocess,'Popen',forbidden)
    monkeypatch.setattr(c.adapter.urllib.request,'urlopen',forbidden)
    monkeypatch.setattr(c.adapter,'run_once',forbidden)


@pytest.mark.parametrize('case',['A01','R01','U01'])
def test_only_system_guidance_changes_and_no_input_is_mutated(case):
    old=c.original.messages(case);before=deepcopy(old);new=c.messages(case)
    assert old==before==c.original.messages(case)
    assert new[0]['content']==c.SYSTEM and new[0]['content']!=old[0]['content']
    assert new[1:]==old[1:]


@pytest.mark.parametrize('case',['A01','R01','U01'])
def test_same_candidate_resource_policy_schema_sampler_and_all_sources(case):
    old=c.adapter.prepare_for_profile(case,c.original.PROFILE,profile=c.adapter.EXPERIMENTAL_PROFILE)
    new=c.prepare(case)
    for k in ('candidate','runtime','resource_profile','proposed_command_port_placeholder','deterministic_preview'):
        assert old[k]==new[k]
    for k in ('source_payload','authoritative_source_payload','source_catalog','source_identities','context','max_tokens','word_target','prerequisites'):
        assert old['plan'][k]==new['plan'][k]
    assert {k:v for k,v in old['plan']['request_settings'].items() if k!='messages'}=={k:v for k,v in new['plan']['request_settings'].items() if k!='messages'}
    assert new['plan']['messages_sha256']==c.adapter.pilot.digest(c.messages(case))
    assert new['actual_prompt_tokens'] is None and not new['inference_authorized']


def test_a01_available_relationships_are_facts_not_case_specific_prompt_answers():
    facts=c.original.model_input('A01')['confirmed_visual_evidence']
    assert facts['item2.colours']==facts['item4.colours']==['navy']
    assert facts['item1.colours']==['white'] and facts['item3.colours']==['brown']
    assert all(facts[f'item{i}.style']==['classic'] for i in range(1,5))
    assert facts['layer1']=={'over':'A01-g4','under':'A01-g1'}
    # No photograph/fixture-specific colour combination, garment ID or answer.
    assert all(word not in c.SYSTEM.lower() for word in ('navy','brown','a01','r01','smart-casual','cafe'))


def test_guidance_requests_relationship_explanations_without_forced_coverage_or_advice():
    for text in ('explain why','upper/lower','footwear colour','saved style labels','over/under',
                 'do not pad','do not force every','Differences are not automatically flaws','null is','50-90'):
        assert text in c.SYSTEM
    assert set(c.original.Commentary.model_fields)=={'evidence_ids','insights','suggestion'}


@pytest.mark.parametrize('case',['A01','R01','U01'])
def test_evidence_enum_is_exactly_confirmed_source_ids(case):
    plan=c.prepare(case)['plan'];schema=plan['request_settings']['response_format']['json_schema']['schema']
    Draft202012Validator.check_schema(schema)
    refs=plan['source_payload']['confirmed_visual_evidence']
    assert set(schema['properties']['evidence_ids']['items']['enum'])==set(refs)
    assert not any(v.startswith(('context.','requirement.')) for v in refs)
    assert 'occasion' not in plan['source_payload'] and 'requirements' not in plan['source_payload']


def test_unknown_never_promoted_or_valid_for_citations():
    data=c.prepare('A01')['plan']['source_payload']
    assert data['unconfirmed_visual_details']['item1.sleeve_length']['state']=='unknown'
    assert 'item1.sleeve_length' not in data['confirmed_visual_evidence']
    raw=json.dumps(dict(evidence_ids=['item1.sleeve_length'],insights=['Scripted unknown-as-known negative.'],suggestion=None))
    assert c.original.inspect_commentary('A01',raw)['state']=='invalid'


def test_r01_conflict_and_fallback_cannot_be_rewritten_by_prose():
    plan=c.prepare('R01');before=c.original.compose('R01')
    assert plan['deterministic_preview']==before
    assert before['occasion_suitability']['requirements'][0]['disposition']=='supported_conflict'
    raw=json.dumps(dict(evidence_ids=['item1.style'],insights=['Scripted negative: this meets every dress code.'],suggestion=None))
    after=c.original.compose('R01',raw)
    assert after['occasion_suitability']==before['occasion_suitability']
    assert after['styling_insight']==[] and not after['model_commentary_published']


def test_schema_and_withholding_are_not_semantic_approval():
    for text in ('Scripted plausible navy colour comparison.','Scripted unsupported seams and fabric claim.'):
        raw=json.dumps(dict(evidence_ids=['item2.colours'],insights=[text],suggestion=None))
        out=c.original.inspect_commentary('A01',raw)
        assert out['state']=='withheld_unverified_prose' and not out['automatic_semantic_verification']
        assert not c.original.compose('A01',raw)['styling_insight']


def test_experimental_run_path_refuses_unbound_c1_approval(tmp_path):
    ap=dict(stage='A',model='qwen35_2b',games_closed=True,maximum_calls=1,cases=['A01'],
        mode='feedback',experiment_id='MockC1NotExecution',feedback_profile=c.PROFILE,
        resource_profile=c.adapter.EXPERIMENTAL_PROFILE.name)
    with pytest.raises(PermissionError):
        c.adapter.require_approval(ap,'A01',c.PROFILE,profile=c.adapter.EXPERIMENTAL_PROFILE)
    assert not (tmp_path/'worker').exists()


@pytest.mark.parametrize('case',['W01','M01','S01','unknown'])
def test_no_additional_candidate_fixture_scope(case):
    with pytest.raises(ValueError):c.prepare(case)
