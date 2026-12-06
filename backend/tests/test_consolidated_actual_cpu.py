"""Explicitly enabled genuine existing spaCy/MiniLM check. Never automatic.

Expected outcomes are committed source input, frozen before execution. No
extraction, GPU inference, live DB, retries, downloads or service changes.
"""
import hashlib,json,os,time,traceback
from pathlib import Path
import pytest

PLAN=Path(__file__).with_name('fixtures')/'consolidated_language_checks.json'
if os.getenv('SMART_WARDROBE_CONSOLIDATED_CPU_PLAN')=='corrections_v2':
    PLAN=PLAN.with_name('consolidated_correction_checks.json')
elif os.getenv('SMART_WARDROBE_CONSOLIDATED_CPU_PLAN') not in (None,'full_v1'):
    raise ValueError('Unregistered consolidated validation plan')


def discrepancies(case,value):
    expected=case['expected'];errors=[]
    if expected.get('unresolved'):
        return [] if value is None or value.get('unresolved') else ['Unsupported or conflicting request accepted']
    if value is None:return ['Supported request was refused']
    if case['consumer']=='assistant':
        if value['semantic_metadata']['primary']!=expected.get('context','none'):errors.append('Context differs')
        if expected.get('fallback') and not value['semantic_metadata']['fallback_invoked']:errors.append('Eligible semantic fallback not exercised')
        groups=(value.get('hard_intent') or {}).get('conditions',{}).get('groups',[])
        if expected.get('style') and not any(c['attribute']=='style' and expected['style'] in c['values'] for g in groups for c in g['conditions']):errors.append('Own appearance condition missing')
    else:
        if value['unresolved']:errors.append('Unexpected clarification')
        if expected.get('context') and {e['interpretation']['context'] for e in value['occasions']}!={expected['context']}:errors.append('Context differs')
        for axis,target in expected.get('objectives',[]):
            if not any(r['axis']==axis and r['value']==target and r['status']=='understood' for r in value['review_objectives']):errors.append('Missing objective '+axis)
        groups=[g for clause in value['clauses'] for g in (clause['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]
    predicates=[c for g in groups for c in g['conditions']]
    for target in expected.get('values',[]):
        if not any(target in c['values'] for c in predicates):errors.append('Missing condition value '+target)
    if expected.get('negative') and not any(g['quantifier']=='none' and any(expected['negative'] in c['values'] for c in g['conditions']) for g in groups):errors.append('Mandatory prohibition lost')
    if expected.get('same_member'):
        wanted=expected['same_member']
        if not any(g['role']==wanted['role'] and g['quantifier']==wanted['quantifier'] and
                all(any(v in c['values'] for c in g['conditions']) for v in wanted['values']) for g in groups):errors.append('Same-member condition binding lost')
    return errors


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_CONSOLIDATED_ACTUAL_CPU')!='true',reason='Requires explicit genuine CPU verification and fresh 8 GiB admission')
def test_frozen_existing_cpu_models_once(tmp_path):
    import psutil,msvcrt,threading
    from app.application.nlp.cpu_resource_guard import guarded_cpu,SemanticResourceUnavailable
    from app.development.mixed_wardrobe import semantic_category_consolidated as assistant
    from app.application.outfit_review import review_request_v15 as review
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    out=Path(os.environ['SMART_WARDROBE_CONSOLIDATED_CPU_EVIDENCE']);out.mkdir(parents=True,exist_ok=True)
    if (out/'OBSERVATIONS.json').exists():pytest.fail('One-use evidence exists; never rerun or overwrite observations')
    available=psutil.virtual_memory().available
    (out/'ADMISSION.json').write_text(json.dumps(dict(available_bytes=available,required_bytes=8*2**30,model_loading_started=False)),encoding='utf8')
    assert available>=8*2**30,'8 GiB preload admission failed; no model loaded'
    frozen=dict(plan=json.loads(PLAN.read_text(encoding='utf8')),plan_sha256=hashlib.sha256(PLAN.read_bytes()).hexdigest(),harness_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        assistant_identity=assistant.model_identity(),reviewer_identity=review.policy_identity())
    (out/'FROZEN.json').write_text(json.dumps(frozen,indent=2),encoding='utf8')
    lease=(out.parent/'recommender_cpu_validation.lock').open('a+b')
    lease.seek(0)
    if not lease.read(1):lease.write(b'0');lease.flush()
    lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_NBLCK,1)
    stop=threading.Event();samples=[];process=psutil.Process()
    def monitor():
        while not stop.wait(.2):samples.append(dict(time=time.time(),available_bytes=psutil.virtual_memory().available,rss=process.memory_info().rss,cpu_percent=process.cpu_percent()))
    thread=threading.Thread(target=monitor,daemon=True);thread.start();observations=[]
    from app.development.mixed_wardrobe import semantic_model as models
    original_load=models.load;traces={}
    try:
        started=time.perf_counter();guarded_cpu(lambda:None);load_seconds=time.perf_counter()-started
        (out/'MODEL_LOAD.json').write_text(json.dumps(dict(models_loaded=True,device='cpu',load_seconds=load_seconds)),encoding='utf8')
        def traced_load():
            syntax,tokenizer,model=original_load()
            def parsed(text):
                doc=syntax(text)
                traces[text]=[dict(text=t.text,idx=t.idx,head=t.head.i,dep=t.dep_,pos=t.pos_,tag=t.tag_,lemma=t.lemma_,space=bool(t.whitespace_),sent_start=t.is_sent_start) for t in doc]
                return doc
            return parsed,tokenizer,model
        traced_load.cache_info=original_load.cache_info
        models.load=traced_load
        for case in frozen['plan']['cases']:
            assert assistant.model_identity()==frozen['assistant_identity'] and review.policy_identity()==frozen['reviewer_identity'],'Frozen candidate changed'
            started=time.perf_counter();value=None;failure=None;traces.clear()
            try:
                if case['consumer']=='assistant':
                    proposal=guarded_cpu(lambda:assistant.propose(case['input']))
                    value=guarded_cpu(lambda:assistant.document(case['input'],proposal))
                else:value=review.interpret(case['input'],'','')
            except SemanticResourceUnavailable:
                raise
            except (AttributeRequestError,ValueError) as error:
                failure=dict(type=type(error).__name__,reason=str(error))
            except Exception:
                failure=dict(type='infrastructure',traceback=traceback.format_exc())
            errors=discrepancies(case,value)
            if failure and failure['type']=='infrastructure':errors.append('Infrastructure failure')
            observations.append(dict(case=case,result=value,failure=failure,discrepancies=errors,dependency_traces=dict(traces),seconds=time.perf_counter()-started))
            (out/'OBSERVATIONS.json').write_text(json.dumps(dict(load_seconds=load_seconds,cases=observations),indent=2),encoding='utf8')
    finally:
        models.load=original_load
        stop.set();thread.join(2);lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_UNLCK,1);lease.close()
        (out/'RESOURCES.json').write_text(json.dumps(dict(samples=samples,runtime_floor_bytes=2*2**30,lease_released=True),indent=2),encoding='utf8')
    assert hashlib.sha256(PLAN.read_bytes()).hexdigest()==frozen['plan_sha256']
    assert not [r for r in observations if r['discrepancies']],[(r['case']['id'],r['discrepancies']) for r in observations if r['discrepancies']]
