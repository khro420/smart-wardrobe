"""Small-model comparison preparation only;no downloads,model loads or GPU tests."""
import importlib.util
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import json
import pytest

SPEC=importlib.util.spec_from_file_location('small_model_pilot',Path(__file__).parents[1]/'scripts/outfit_review_model_pilot.py')
p=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(p)


@pytest.mark.parametrize('case',['R01','A01','W01','M01','U01','S01'])
def test_same_frozen_facts_layers_requirements_and_prompt_are_model_independent(case):
    row,proof,occasion=p.load_case(case)
    v=p.plan(case);c=p.source_reader.compile_context(proof,occasion)
    assert v['source_payload']['independent_requirement_comparisons']==c['requirements']
    assert v['source_payload']['original_request']==occasion.original_text
    assert v['messages_sha256']==p.digest(v['messages'])
    assert v['messages'][0]['content']==p.SYSTEM
    for i,g in zip(c['inventory'],v['source_payload']['garments']):
        assert g['id']==i['id']
        for name,value in g['attributes'].items():
            source=c['references'][i['alias']+'.'+name]
            assert (value['state'],value['values'],value['provenance'])==(source['state'],source['value'],source['origin'])
    assert v['source_payload']['layers']==[e['value'] for e in c['references'].values() if e['kind']=='layer']
    assert v['max_tokens']==384 and v['context']==4096 and v['actual_prompt_tokens'] is None
    assert 'response_format' not in v['request_settings']
    assert v['request_settings']['chat_template_kwargs']=={'enable_thinking':False}
    assert v['model']['projector'] is None and not v['model']['loaded']


def approval():return dict(stage='A',model='qwen35_2b',games_closed=True,cases=['R01','A01'],maximum_calls=2)
def preflight():return dict(available_ram_gib=8.5,gpu_free_mib=4000,consecutive_quiet_activity_samples=5)


@pytest.mark.parametrize('bad',['no_approval','games','stage','model','case','ram','vram','quiet','jobs','worker','foreground'])
def test_existing_floors_and_additional_fit_or_approval_conditions_cannot_be_bypassed(bad):
    a=approval();m=preflight();v=p.plan('R01');jobs=dict(processing=0);workers=[];fg=True
    if bad=='no_approval':a=None
    elif bad=='games':a['games_closed']=False
    elif bad=='stage':a['stage']='B'
    elif bad=='model':a['model']='qwen35_4b'
    elif bad=='case':v['case']='W01'
    elif bad=='ram':m['available_ram_gib']=7.99
    elif bad=='vram':m['gpu_free_mib']=3500
    elif bad=='quiet':m['consecutive_quiet_activity_samples']=4
    elif bad=='jobs':jobs['processing']=1
    elif bad=='worker':workers=[999]
    else:fg=None
    with pytest.raises(ValueError):p.admission(v,a,m,jobs=jobs,workers=workers,foreground_ok=fg)


def test_original_runtime_floors_not_lowered_and_full_gpu_headroom_is_additional():
    v=p.plan('R01')
    assert v['prerequisites']['preload_ram_gib']==8 and v['prerequisites']['runtime_ram_gib']==2
    assert v['prerequisites']['free_vram_mib']==512
    p.admission(v,approval(),preflight(),jobs=dict(processing=0),workers=[],foreground_ok=True)


def test_guard_wraps_one_attempt_and_safe_exit_without_starting_worker(tmp_path):
    events=[]
    class Job:
        def __enter__(self):events.append('job_enter');return self
        def __exit__(self,*a):events.append('job_exit')
    class Guard:
        def __init__(self,*a,**kw):pass
        def __enter__(self):events.append('guard_enter');return self
        def __exit__(self,*a):events.append('guard_exit')
        def preflight(self):events.append('preflight');return preflight()
        def safe(self):events.append('safe')
    kw=dict(jobs=lambda:dict(processing=0),workers=lambda:[],foreground_ok=lambda:True,guard_factory=Guard,job_factory=Job)
    with p.guarded_scope(tmp_path,{},p.plan('R01'),approval(),**kw):events.append('bounded_operation')
    assert events==['job_enter','guard_enter','preflight','safe','bounded_operation','safe','guard_exit','job_exit']
    with pytest.raises(FileExistsError):
        with p.guarded_scope(tmp_path,{},p.plan('R01'),approval(),**kw):pytest.fail('Must not repeat operation')
    with pytest.raises(ValueError):
        with p.guarded_scope(tmp_path,{},p.plan('R01'),None,**kw):pytest.fail('Must not reach guard without approval')


@pytest.mark.parametrize('tokens',[None,0,True,3649,4096])
def test_actual_tokenized_template_budget_required_no_byte_token_guess_or_truncation(tokens):
    with pytest.raises(ValueError):p.check_token_budget(tokens)


def test_valid_budget_and_complete_raw_record_do_not_establish_fashion_accuracy():
    p.check_token_budget(2000)
    v=p.plan('A01');raw='The navy jacket is over the white shirt.'
    r=p.record(v,raw,finish_reason='stop',actual_prompt_tokens=1500,metrics={'source':'CPU_mock_not_measured_inference'})
    assert r['raw']==raw and r['raw_sha256']==sha256(raw.encode()).hexdigest()
    assert r['complete'] and not r['word_target_met']
    assert not r['automatic_factual_or_fashion_acceptance'] and not r['publication']
    assert r['human_fashion_reference'] is None and not r['scoring_performed']
    a=p.audit_fragment(r,start=0,end=len(raw),quote=raw,classification='directly_supported',source_refs=['layer1'],reason='Exact confirmed layer order and known colours')
    assert a['quote']==raw
    with pytest.raises(ValueError):p.audit_fragment(r,start=0,end=len(raw),quote=raw,classification='directly_supported',source_refs=['invented.material'],reason='Invalid ref')


@pytest.mark.parametrize('finish',['length','error'])
def test_failed_or_truncated_generation_is_retained_without_repair(finish):
    raw='Unfinished unsupported cotton claim'
    result=p.record(p.plan('R01'),raw,finish_reason=finish,actual_prompt_tokens=1000,metrics={})
    assert result['raw']==raw and not result['complete'] and not result['publication']


def test_original_fixture_and_negative_output_hashes_are_preserved():
    before=p.BANK.read_bytes()
    for row in json.loads(before)['cases']:
        p.prepare_case(row['id'])
        if 'exposed_qualitative_negative' in row:
            old=row['exposed_qualitative_negative']
            assert sha256(old['raw'].encode()).hexdigest()==old['sha256']
    assert p.BANK.read_bytes()==before
