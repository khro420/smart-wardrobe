"""C4 frozen cross-outfit eligibility; mocks only, never real model outputs."""
from copy import deepcopy
from pathlib import Path
import json,time
import pytest

from tests import test_outfit_review_c1_registration as registration
from tests import test_outfit_review_qwen35_adapter as legacy
from tests.test_outfit_review_preload_policy import rig
from app.application.outfit_review import preload_policy as p
from app.application.outfit_review.guard import Guard
import outfit_review_commentary_prompt_c1 as c

a=legacy.a


def approval(case):
    experiment='MockC4'+case;now=time.time()
    plan=a.prepare_for_profile(case,c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    return dict(stage='A',model='qwen35_2b',mode='feedback',games_closed=True,cases=[case],maximum_calls=1,
        experiment_id=experiment,resource_profile=a.EXPERIMENTAL_PROFILE.name,feedback_profile=c.PROFILE,
        issued_at=now-1,expires_at=now+120,binding=a.execution_binding(plan,experiment))


@pytest.fixture(autouse=True)
def forbidden_native(monkeypatch):
    def forbidden(*args,**kw):pytest.fail('No native process, real tokenization or HTTP in C4 CPU tests')
    monkeypatch.setattr(a.subprocess,'Popen',forbidden)
    monkeypatch.setattr(a.urllib.request,'urlopen',forbidden)


@pytest.mark.parametrize('case',['R01','U01'])
def test_preparation_keeps_exact_c1_guidance_a4_sources_schema_and_numeric_policy(case):
    new=a.prepare_for_profile(case,c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    old=a.prepare_for_profile(case,c.original.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    assert new['feedback_profile']==c.PROFILE and new['plan']['messages'][0]['content']==c.SYSTEM
    assert new['plan']['messages'][1:]==old['plan']['messages'][1:]
    for key in ('source_payload','source_catalog','source_identities','authoritative_source_payload'):
        assert new['plan'][key]==old['plan'][key]
    assert {k:v for k,v in new['plan']['request_settings'].items() if k!='messages'}=={k:v for k,v in old['plan']['request_settings'].items() if k!='messages'}
    assert new['resource_profile']==old['resource_profile'] and new['candidate']==old['candidate']
    assert new['proposed_command_port_placeholder']==old['proposed_command_port_placeholder']
    a.require_approval(approval(case),case,c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)


@pytest.mark.parametrize('approved,requested',[('A01','R01'),('A01','U01'),('R01','U01'),('U01','R01'),('R01','A01'),('U01','A01')])
def test_approval_cannot_be_used_for_a_different_case(approved,requested,tmp_path):
    def no_guard(*args,**kw):pytest.fail('Mismatched approval reached model/guard work')
    with pytest.raises(PermissionError):a.run_once(requested,tmp_path/'unused',approval(approved),
        profile=a.EXPERIMENTAL_PROFILE,feedback_profile=c.PROFILE,_scope=no_guard,_verify=no_guard)
    assert not (tmp_path/'unused').exists()


@pytest.mark.parametrize('case',['R01','U01'])
def test_case_label_change_cannot_transplant_binding(case):
    ap=approval('A01');ap['cases']=[case]
    ap['binding']['case']=case
    with pytest.raises(PermissionError):a.require_approval(ap,case,c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)


@pytest.mark.parametrize('case',['R01','U01'])
def test_batch_or_multi_call_approval_is_rejected(case):
    for scope,count in ((['R01','U01'],1),(['R01','U01'],2),([case],2),([case,case],1)):
        ap=approval(case);ap.update(cases=scope,maximum_calls=count)
        with pytest.raises(PermissionError):a.require_approval(ap,case,c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)


@pytest.mark.parametrize('case',['R01','U01'])
def test_new_cases_do_not_expand_a4_initial_or_production_permissions(case,tmp_path):
    ap=approval(case)
    for policy in (p.OFFLINE_INITIAL,p.PRODUCTION):
        with pytest.raises((ValueError,PermissionError)):Guard.for_offline_qwen35(tmp_path,{},
            preload_policy=policy,approval=ap,case=case,candidate_sha=a.MODEL_SHA)
    with pytest.raises(PermissionError):a.require_approval(ap,case,c.PROFILE,profile=a.INITIAL_PROFILE)
    a4={**ap,'feedback_profile':c.original.PROFILE}
    with pytest.raises(PermissionError):a.require_approval(a4,case,c.original.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    assert Guard(tmp_path,{}).preload_policy is p.PRODUCTION and p.PRODUCTION.ram_gib==8


def test_c1_cannot_fall_back_to_pilot_production_admission_without_policy():
    plan=a.prepare_for_profile('U01',c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)['plan']
    with pytest.raises(ValueError,match='explicit experimental'):
        a.pilot.admission(plan,approval('U01'),dict(available_ram_gib=9,gpu_free_mib=5000,consecutive_quiet_activity_samples=5),
            jobs=dict(processing_jobs=0,visualisations=0,group_visualisations=0),workers=[],foreground_ok=True)


def test_r01_independent_conflict_is_not_in_model_authority():
    plan=a.prepare_for_profile('R01',c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    v=plan['deterministic_preview']
    assert v['occasion_suitability']['requirements'][0]['disposition']=='supported_conflict'
    assert 'occasion' not in plan['plan']['source_payload'] and 'requirements' not in plan['plan']['source_payload']
    raw=json.dumps(dict(evidence_ids=['item1.style'],insights=['Scripted negative: this meets every dress code.'],suggestion=None))
    assert c.original.compose('R01',raw)['occasion_suitability']==v['occasion_suitability']
    assert c.original.compose('R01',raw)['styling_insight']==[]


def test_u01_uncertain_values_are_not_known_and_abstention_is_valid():
    plan=a.prepare_for_profile('U01',c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)['plan']
    data=plan['source_payload'];known=data['confirmed_visual_evidence']
    assert known['item1.colours']==['white'] and known['item1.style']==['casual']
    assert known['item2.pattern']==['plain']
    for ref in ('item1.pattern','item2.category','item2.colours','item2.style'):
        assert ref not in known and ref in data['unconfirmed_visual_details']
    assert data['unconfirmed_visual_details']['item2.colours']['possible_values']==['blue','grey']
    invented=json.dumps(dict(evidence_ids=['item2.colours'],insights=['Scripted unqualified blue lower garment.'],suggestion=None))
    assert c.original.inspect_commentary('U01',invented)['state']=='invalid'
    abstain=json.dumps(dict(evidence_ids=[],insights=[],suggestion=None))
    assert c.original.inspect_commentary('U01',abstain)['state']=='missing'
    assert c.original.compose('U01',abstain)['unknown_details']==c.original.compose('U01')['unknown_details']


def setup(case,tmp_path,rig,monkeypatch):
    ap=approval(case)
    unused,h,kw=registration.setup(tmp_path,rig,monkeypatch)
    monkeypatch.setattr(legacy,'approval',lambda mode:ap)
    lower=kw['_http']
    def http(*args):
        call=lower(*args)
        def request(endpoint,body=None,timeout=5):
            if endpoint=='/v1/chat/completions':
                h.posts+=1
                assert body['messages']==c.messages(case) and body['max_tokens']==256
                refs=c.original.model_input(case)['confirmed_visual_evidence']
                return dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(dict(
                    evidence_ids=[next(iter(refs))],insights=['CPU scripted research response;not real model evidence.'],suggestion=None))))],usage=dict(completion_tokens=20))
            return call(endpoint,body,timeout)
        return request
    kw['_http']=http
    return ap,h,kw


@pytest.mark.parametrize('case',['R01','U01'])
def test_actual_shared_guard_pilot_adapter_mock_path_is_case_bound_one_call_and_withheld(case,tmp_path,rig,monkeypatch):
    ap,h,kw=setup(case,tmp_path,rig,monkeypatch)
    result=h.run(case=case,**kw)
    assert h.posts==h.spawns==1 and not h.alive
    assert result['execution_backend']=='INJECTED_CPU_TEST_HOOKS'
    assert result['case']==case and result['provenance']['feedback_profile']==c.PROFILE
    assert result['feedback']['publication'] is False and result['feedback']['presentation']['styling_insight']==[]
    assert result['feedback']['presentation']==c.original.compose(case,result['feedback']['raw'])
    pre=json.loads((h.folder/'PREFLIGHT.json').read_text());assert len(pre['memory_stability'])==11
    assert pre['resource_policy']['ram_gib']==7 and pre['resource_policy']['commit_gib']==6
    request=json.loads((h.folder/'REQUEST.json').read_text());assert request['messages'][0]['content']==c.SYSTEM
    assert request['chat_template_kwargs']=={'enable_thinking':False}
    assert (h.folder/'PRESPAWN_RESOURCES.json').exists()


@pytest.mark.parametrize('case',['R01','U01'])
def test_each_attempt_refuses_reused_id_without_running_other_case(case,tmp_path,rig,monkeypatch):
    ap,h,kw=setup(case,tmp_path,rig,monkeypatch);h.run(case=case,**kw)
    h.folder=tmp_path/'repeat'
    with pytest.raises(FileExistsError):h.run(case=case,**kw)
    assert h.posts==h.spawns==1


@pytest.mark.parametrize('case',['R01','U01'])
def test_case_expiry_and_failed_admission_do_not_spawn_or_retry(case,tmp_path,rig,monkeypatch):
    ap,h,kw=setup(case,tmp_path,rig,monkeypatch);rig.ram=6.9
    with pytest.raises(RuntimeError,match='below selected policy'):h.run(case=case,**kw)
    assert h.spawns==h.posts==0
    ap['expires_at']=time.time()-1
    with pytest.raises(PermissionError):a.require_approval(ap,case,c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)


@pytest.mark.parametrize('case',['R01','U01'])
def test_failed_generation_never_automatically_retries(case,tmp_path,rig,monkeypatch):
    ap,h,kw=setup(case,tmp_path,rig,monkeypatch);lower=kw['_http']
    def http(*args):
        call=lower(*args)
        def request(endpoint,body=None,timeout=5):
            if endpoint=='/v1/chat/completions':
                h.posts+=1;raise OSError('MOCK generation refusal')
            return call(endpoint,body,timeout)
        return request
    kw['_http']=http
    with pytest.raises(OSError):h.run(case=case,**kw)
    assert h.spawns==h.posts==1 and not h.alive and not (h.folder/'RESULT.json').exists()
