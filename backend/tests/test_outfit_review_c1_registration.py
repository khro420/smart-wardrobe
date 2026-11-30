"""CPU-only explicit C1 dispatch, authorization binding and shared guard tests."""
from copy import deepcopy
from dataclasses import asdict,replace
import json,time
from types import SimpleNamespace
import pytest
from tests import test_outfit_review_qwen35_adapter as old
from tests import test_outfit_review_preload_policy as protected
from tests.test_outfit_review_preload_policy import rig
import outfit_review_commentary_prompt_c1 as c
from app.application.outfit_review import preload_policy as p
from app.application.outfit_review.guard import Guard

a=old.a


def approval(experiment='MockC2Only'):
    plan=a.prepare_for_profile('A01',c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    now=time.time()
    return dict(stage='A',model='qwen35_2b',games_closed=True,cases=['A01'],maximum_calls=1,
        mode='feedback',experiment_id=experiment,feedback_profile=c.PROFILE,
        resource_profile=a.EXPERIMENTAL_PROFILE.name,issued_at=now-1,expires_at=now+120,
        binding=a.execution_binding(plan,experiment))


@pytest.fixture(autouse=True)
def no_real_execution(monkeypatch):
    def forbidden(*args,**kw):pytest.fail('No native model/process/network execution during CPU registration')
    monkeypatch.setattr(a.subprocess,'Popen',forbidden)
    monkeypatch.setattr(a.urllib.request,'urlopen',forbidden)


def check(ap,**kw):
    a.require_approval(ap,kw.pop('case','A01'),kw.pop('feedback_profile',c.PROFILE),
        profile=kw.pop('profile',a.EXPERIMENTAL_PROFILE))


def test_explicit_c1_dispatch_and_binding_are_distinct_without_changing_a4():
    before=a.prepare_for_profile('A01',c.original.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    plan=a.prepare_for_profile('A01',c.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    assert plan==c.prepare('A01') and plan['feedback_profile']==c.PROFILE
    assert plan['plan']['messages']==c.messages('A01')
    assert a.prepare_for_profile('A01',c.original.PROFILE,profile=a.EXPERIMENTAL_PROFILE)==before
    assert plan['plan']['request_settings']['response_format']==before['plan']['request_settings']['response_format']
    assert plan['resource_profile']==before['resource_profile']
    check(approval())


def test_a4_historical_approval_contract_unchanged():
    legacy=protected.approval()
    a.require_approval(legacy,'A01',c.original.PROFILE,profile=a.EXPERIMENTAL_PROFILE)
    assert 'issued_at' not in legacy and 'binding' not in legacy
    p.validate_offline_approval(p.OFFLINE_EXPERIMENTAL,legacy,'A01',a.MODEL_SHA)


def test_c1_cannot_reuse_a4_approval_or_only_relabel_it():
    ap=protected.approval()
    with pytest.raises(PermissionError):check(ap)
    ap['feedback_profile']=c.PROFILE
    with pytest.raises(PermissionError):check(ap)


@pytest.mark.parametrize('field',['issued_at','expires_at','binding','resource_profile','experiment_id','games_closed','model','cases','maximum_calls','mode','feedback_profile'])
def test_missing_approval_fields_refuse_before_any_model_or_guard_work(tmp_path,field):
    ap=approval();ap.pop(field)
    def forbidden(*args,**kw):pytest.fail('Invalid authorization reached guard or artifact initialization')
    with pytest.raises(PermissionError):
        a.run_once('A01',tmp_path/'unused',ap,profile=a.EXPERIMENTAL_PROFILE,feedback_profile=c.PROFILE,
            _scope=forbidden,_verify=forbidden)
    assert not (tmp_path/'unused').exists()


@pytest.mark.parametrize('field,value',[('model','qwen35_4b'),('cases',['R01']),('cases',['A01','R01']),
    ('maximum_calls',2),('maximum_calls',True),('mode','load-only'),('games_closed',False),
    ('resource_profile',p.OFFLINE_INITIAL.name),('experiment_id',''),('experiment_id','bad/id'),
    ('experiment_id','x'*65),('feedback_profile',c.original.PROFILE)])
def test_scope_mismatch_and_invalid_records_fail_closed(field,value):
    ap=approval();ap[field]=value
    with pytest.raises(PermissionError):check(ap)


@pytest.mark.parametrize('field,value',[('issued_at',None),('expires_at',None),('issued_at',True),
    ('expires_at',float('nan')),('expires_at',float('inf')),('issued_at','today')])
def test_invalid_time_fields_fail_closed(field,value):
    ap=approval();ap[field]=value
    with pytest.raises(PermissionError):check(ap)


@pytest.mark.parametrize('kind',['expired','future','equal','overlong'])
def test_expired_future_or_unbounded_approval_refused(kind):
    ap=approval();now=time.time()
    if kind=='expired':ap.update(issued_at=now-60,expires_at=now-1)
    elif kind=='future':ap.update(issued_at=now+60,expires_at=now+120)
    elif kind=='equal':ap.update(issued_at=now,expires_at=now)
    else:ap.update(issued_at=now-1,expires_at=now+901)
    with pytest.raises(PermissionError):check(ap)


@pytest.mark.parametrize('field',['model_sha256','runtime_sha256','input_sha256','resource_profile_sha256',
    'request_settings_sha256','runtime_settings_sha256','source_identities','preload_policy','experiment_id','feedback_profile','case'])
def test_content_and_experiment_binding_tampering_refused(field):
    ap=approval()
    if field=='source_identities':ap['binding'][field]['PROOF.json']='0'*64
    elif field=='preload_policy':ap['binding'][field]['ram_gib']=6
    else:ap['binding'][field]='0'*64
    with pytest.raises(PermissionError):check(ap)


def test_extra_binding_and_wrong_occasion_source_are_not_accepted():
    ap=approval();ap['binding']['extra']='unapproved'
    with pytest.raises(PermissionError):check(ap)
    ap=approval();ap['binding']['source_identities']['OCCASION.json']='0'*64
    with pytest.raises(PermissionError):check(ap)


def test_current_prompt_mutation_invalidates_earlier_approval(monkeypatch):
    ap=approval();monkeypatch.setattr(c,'SYSTEM',c.SYSTEM+' CPU-only tamper control.')
    with pytest.raises(PermissionError):check(ap)


def test_c1_refuses_wrong_case_initial_or_production_policy(tmp_path):
    ap=approval()
    for profile in (a.INITIAL_PROFILE,):
        with pytest.raises(PermissionError):check(ap,profile=profile)
    with pytest.raises(PermissionError):check(ap,case='R01')
    for policy in (p.PRODUCTION,p.OFFLINE_INITIAL):
        with pytest.raises((ValueError,PermissionError)):
            Guard.for_offline_qwen35(tmp_path,{},preload_policy=policy,approval=ap,case='A01',candidate_sha=a.MODEL_SHA)
    with pytest.raises(PermissionError):Guard(tmp_path,{},preload_policy=p.OFFLINE_EXPERIMENTAL)
    assert Guard(tmp_path,{}).preload_policy==p.PRODUCTION and p.PRODUCTION.ram_gib==8


def test_shared_guard_also_rejects_expired_c1(tmp_path):
    ap=approval();ap['expires_at']=time.time()-1
    with pytest.raises(PermissionError):Guard.for_offline_qwen35(tmp_path,{},preload_policy=p.OFFLINE_EXPERIMENTAL,
        approval=ap,case='A01',candidate_sha=a.MODEL_SHA)


def setup(tmp_path,rig,monkeypatch,*,degrade=None):
    ap=approval()
    monkeypatch.setattr(protected,'approval',lambda:deepcopy(ap))
    h,kw=protected.adapter_setup(tmp_path,rig,monkeypatch,before_loading=degrade)
    monkeypatch.setattr(old,'approval',lambda mode:ap)
    kw['feedback_profile']=c.PROFILE
    return ap,h,kw


def test_c1_actual_guard_pilot_adapter_mock_execution_is_one_call_and_withheld(tmp_path,rig,monkeypatch):
    ap,h,kw=setup(tmp_path,rig,monkeypatch)
    result=h.run(case='A01',**kw)
    request=json.loads((h.folder/'REQUEST.json').read_text())
    assert request['messages']==c.messages('A01') and request['max_tokens']==256
    assert request['chat_template_kwargs']=={'enable_thinking':False}
    assert h.posts==h.spawns==1 and not h.alive
    assert result['provenance']['feedback_profile']==c.PROFILE
    assert result['feedback']['commentary_audit']['state']=='withheld_unverified_prose'
    assert result['feedback']['presentation']['styling_insight']==[] and result['feedback']['publication'] is False
    assert (h.folder/'PRESPAWN_RESOURCES.json').exists()
    prepared=json.loads((h.folder/'PREPARED.json').read_text())
    assert prepared['resource_profile']==asdict(a.EXPERIMENTAL_PROFILE)
    preflight=json.loads((h.folder/'PREFLIGHT.json').read_text())
    assert len(preflight['memory_stability'])==11
    assert preflight['resource_policy']==asdict(p.OFFLINE_EXPERIMENTAL)


@pytest.mark.parametrize('kind',['ram','commit','gpu','identity','jobs','concurrent','expired'])
def test_c1_pre_spawn_refusal_still_prevents_model_execution(tmp_path,rig,monkeypatch,kind):
    def degrade(h):
        if kind=='ram':rig.ram=6.9
        elif kind=='commit':rig.commit=5.9
        elif kind=='gpu':rig.guards[0].free_gpu=3500
        elif kind=='expired':ap['expires_at']=time.time()-1
    ap,h,kw=setup(tmp_path,rig,monkeypatch,degrade=degrade)
    if kind=='identity':kw['_identity']=lambda pid:dict(pid=pid,changed=bool(rig.calls))
    elif kind=='jobs':kw['_jobs']=lambda:dict(processing_jobs=int(rig.calls>12),visualisations=0,group_visualisations=0)
    elif kind=='concurrent':kw['_workers']=lambda:[999] if rig.calls>12 else []
    with pytest.raises((PermissionError,RuntimeError,ValueError)):h.run(case='A01',**kw)
    assert h.spawns==h.posts==0 and not (h.folder/'RESULT.json').exists()


def test_c1_expiry_after_loading_refuses_generation_and_cleans_up(tmp_path,rig,monkeypatch):
    ap,h,kw=setup(tmp_path,rig,monkeypatch);lower=kw['_http']
    def http(*args):
        call=lower(*args)
        def request(endpoint,body=None,timeout=5):
            result=call(endpoint,body,timeout)
            if endpoint=='/tokenize':ap['expires_at']=time.time()-1
            return result
        return request
    kw['_http']=http
    # Harness approval is copied at entry: mutate that exact admitted record.
    monkeypatch.setattr(old,'approval',lambda mode:ap)
    with pytest.raises(PermissionError):h.run(case='A01',**kw)
    assert h.spawns==1 and h.posts==0 and not h.alive and not (h.folder/'RESULT.json').exists()


def test_c1_experiment_cannot_repeat_or_fall_back_to_a4(tmp_path,rig,monkeypatch):
    ap,h,kw=setup(tmp_path,rig,monkeypatch);h.run(case='A01',**kw)
    h.folder=tmp_path/'another-output'
    with pytest.raises(FileExistsError):h.run(case='A01',**kw)
    assert h.posts==h.spawns==1
    with pytest.raises(ValueError):a.prepare_for_profile('A01','source_separated_commentary_unknown',profile=a.EXPERIMENTAL_PROFILE)


def test_distinct_experiment_id_needs_new_binding():
    ap=approval();ap['experiment_id']='ChangedWithoutApproval'
    with pytest.raises(PermissionError):check(ap)


def test_c1_cannot_reuse_an_experiment_previously_used_for_r01(tmp_path,rig,monkeypatch):
    ap,h,kw=setup(tmp_path,rig,monkeypatch)
    prior=h.lease.parent/'qwen35-attempts'/ap['experiment_id'];prior.mkdir(parents=True)
    (prior/'R01.json').write_text('prior attempt;must stay intact')
    with pytest.raises(FileExistsError):h.run(case='A01',**kw)
    assert h.posts==h.spawns==0 and (prior/'R01.json').read_text()=='prior attempt;must stay intact'


def test_c1_unknown_or_changed_resource_profile_is_not_normalized():
    with pytest.raises(ValueError):a.prepare_for_profile('A01',c.PROFILE,profile=replace(a.EXPERIMENTAL_PROFILE,preload_ram_gib=6))


def test_c1_http_failure_retains_evidence_without_retry_or_a4_fallback(tmp_path,rig,monkeypatch):
    ap,h,kw=setup(tmp_path,rig,monkeypatch);lower=kw['_http']
    def http(*args):
        call=lower(*args)
        def request(endpoint,body=None,timeout=5):
            if endpoint=='/v1/chat/completions':
                h.posts+=1
                assert body['messages'][0]['content']==c.SYSTEM
                raise OSError('MOCK C1 generation failure')
            return call(endpoint,body,timeout)
        return request
    kw['_http']=http
    with pytest.raises(OSError):h.run(case='A01',**kw)
    assert h.spawns==h.posts==1 and not h.alive
    assert (h.folder/'FAILURE.json').exists() and not (h.folder/'RESULT.json').exists()
