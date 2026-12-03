"""Explicitly authorized targeted genuine CPU check, never collected as accuracy."""
import hashlib,json,os,time,threading,traceback
from pathlib import Path
import pytest
from tests.test_manual_ui_transport import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,sports_control,configure_review,image,review_body)


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_CATEGORY_ACTUAL_CPU')!='true',reason='One authorized guarded genuine NLP batch required')
def test_targeted_category_requests_genuine_cpu(mixed,monkeypatch,tmp_path,request):
    import httpx,psutil,msvcrt
    from app.application.recommendation import registered_recommendations as dispatch
    from app.application.outfit_review import review_dispatch,review_intent_semantics,review_request_v13
    from app.development.mixed_wardrobe import semantic_model as models,semantic_category as language
    client,_,wearer,ids,_,_=mixed;client.base_url=httpx.URL('http://localhost')
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,'activity_category_v1')
    configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CATEGORY)
    sports_control(client,ids);module=dispatch.active()
    out=Path(os.environ['SMART_WARDROBE_CATEGORY_EVIDENCE']);out.mkdir(parents=True,exist_ok=True)
    cases=Path(__file__).with_name('fixtures').joinpath('occasion_category_requests.json').read_bytes()
    frozen=out/'FROZEN.json';assert frozen.is_file(),'Freeze exact cases/source/expectations before loading'
    identity=json.loads(frozen.read_text());assert identity['cases_sha256']==hashlib.sha256(cases).hexdigest()
    assert identity['model_identity']==language.model_identity()
    assert identity['reviewer_source_sha256']==hashlib.sha256(Path(review_request_v13.__file__).read_bytes()).hexdigest()
    root=Path(__file__).parents[2]
    def source_unchanged():
        assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==sha for name,sha in identity['source_files'].items())
    source_unchanged()
    # Metadata/transport is checked before the first model-loading boundary.
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['selection_version']==module.VERSION
    assert client.get('/api/v1/outfit-reviews/clothes/capabilities').status_code==200
    ram=psutil.virtual_memory().available
    (out/'ADMISSION.json').write_text(json.dumps(dict(available_ram_gib=ram/2**30,preload_floor_gib=8,runtime_floor_gib=2)))
    if ram<8*2**30:pytest.fail('Admission deferred before loading: below unchanged 8 GiB RAM floor')
    lease=out.parent.parent.joinpath('recommender_cpu_validation.lock').open('a+b');lease.seek(0)
    if not lease.read(1):lease.write(b'0');lease.flush()
    lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_NBLCK,1)
    def unlock():
        lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_UNLCK,1);lease.close()
    request.addfinalizer(unlock)
    samples=[];stop=threading.Event();me=psutil.Process()
    def monitor():
        while not stop.wait(.2):samples.append(dict(time=time.time(),available_ram_gib=psutil.virtual_memory().available/2**30,rss_gib=me.memory_info().rss/2**30,cpu_percent=me.cpu_percent()))
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    def finish():
        stop.set();thread.join(2);(out/'RESOURCES.json').write_text(json.dumps(dict(samples=samples,unsafe=[s for s in samples if s['available_ram_gib']<2]),indent=2))
    request.addfinalizer(finish)
    with (out/'MODEL_BATCH_STARTED.json').open('x') as f:json.dump(dict(started_at=time.time(),maximum_requests=20,automatic_retry=False),f)
    start=time.perf_counter();module._guarded_cpu(lambda:None);load_seconds=time.perf_counter()-start
    original_load=models.load;syntax,tokenizer,model=original_load();assert next(model.parameters()).device.type=='cpu'
    traces=dict(syntax={},scores={},classifiers={})
    def parsed(raw):
        doc=syntax(raw);traces['syntax'][raw]=[dict(text=t.text,space=bool(t.whitespace_),head=t.head.i,dep=t.dep_,pos=t.pos_,tag=t.tag_,lemma=t.lemma_,sent_start=t.is_sent_start) for t in doc];return doc
    def loaded():return parsed,tokenizer,model
    loaded.cache_info=original_load.cache_info;monkeypatch.setattr(models,'load',loaded)
    from app.development.mixed_wardrobe import semantic_shared_corrected as source_language
    score=source_language.score;classify=review_intent_semantics.classify
    def scored(raw,**kw):
        value=score(raw,**kw);traces['scores'][('purpose:' if kw.get('purpose') else '')+raw]=value;return value
    def classified(raw):
        value=classify(raw);traces['classifiers'][raw]=value;return value
    monkeypatch.setattr(source_language,'score',scored);monkeypatch.setattr(review_intent_semantics,'classify',classified)
    results=[];data=json.loads(cases);started=time.perf_counter();base='/api/v1/outfit-reviews/clothes'
    def preserve():
        (out/'LANGUAGE_TRACES.json').write_text(json.dumps(traces,indent=2),encoding='utf8')
        (out/'PARTIAL_RESULTS.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    request.addfinalizer(preserve)
    for index,(raw,wanted,subtype) in enumerate(data['assistant'],1):
        if psutil.virtual_memory().available<2*2**30:raise models.ModelUnavailable('Runtime RAM floor reached; batch stopped without retry')
        begin=time.perf_counter();record=dict(id='A'+str(index).zfill(2),raw=raw,expected=dict(outcome=wanted,subtype=subtype))
        try:
            response=post(client,wearer,raw);body=response.json();record.update(http=response.status_code,body=body)
            proof=body.get('provenance',{}).get('registered_wardrobe_selection',{});intent=proof.get('decision',{}).get('intent',{})
            a=intent.get('semantic_metadata',{}).get('activity_context')
            record['activity']=a
            record['passed']=(response.status_code==201 and (a or {}).get('subtype')==subtype if wanted=='Selected' else response.status_code==422)
        except Exception as e:record.update(passed=False,error=type(e).__name__,traceback=traceback.format_exc())
        record['seconds']=time.perf_counter()-begin;results.append(record)
        (out/(record['id']+'.json')).write_text(json.dumps(record,indent=2),encoding='utf8');preserve()
    for index,(raw,category,lower,style,subtype,diagnostic) in enumerate(data['reviewer'],1):
        if psutil.virtual_memory().available<2*2**30:raise models.ModelUnavailable('Runtime RAM floor reached; batch stopped without retry')
        begin=time.perf_counter();record=dict(id='R'+str(index).zfill(2),raw=raw,expected=dict(category=category,subtype=subtype,diagnostic=diagnostic))
        try:
            photo=client.post(base+'/photos',files={'file':('synthetic-control.png',image(),'image/png')},data={'permission':'true'});assert photo.status_code==201
            body=review_body(raw,style);body['review_request_version']=review_dispatch.CATEGORY
            body['garments'][0].update(category=category,colours=dict(state='observed',values=['black']))
            body['garments'][1]['category']=lower
            response=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body);value=response.json();record.update(http=response.status_code,body=value)
            a=value.get('occasion_feedback',{}).get('review_assessment',{});req=a.get('request',{});ev=a.get('appearance_evaluation',{})
            activity=(req.get('occasions') or [{}])[-1].get('activity_context')
            ok=response.status_code==200 and not req.get('unresolved') and (activity or {}).get('subtype')==subtype
            if diagnostic in ('category_mismatch','unknown_category'):
                ok=ok and any(c.get('reference_diagnostic',{}).get('issue')==diagnostic for c in ev.get('clarifications',[])) and 'needs clarification' in ev.get('overall','')
            if diagnostic=='exact':ok=ok and not any(c.get('reference_diagnostic') for c in ev.get('clarifications',[]))
            if diagnostic=='no_lower_default':ok=ok and not any(d['dimension']=='category_preference' and body['garments'][1]['id'] in d['garment_ids'] for d in ev.get('dimensions',[]))
            if subtype and diagnostic!='no_lower_default':ok=ok and any(d['dimension']=='category_preference' for d in ev.get('dimensions',[]))
            record['passed']=bool(ok)
        except Exception as e:record.update(passed=False,error=type(e).__name__,traceback=traceback.format_exc())
        record['seconds']=time.perf_counter()-begin;results.append(record)
        (out/(record['id']+'.json')).write_text(json.dumps(record,indent=2),encoding='utf8');preserve()
    summary=dict(genuine_cpu=True,total=len(results),passed=sum(r['passed'] for r in results),failed=[r['id'] for r in results if not r['passed']],load_seconds=load_seconds,execution_seconds=time.perf_counter()-started,live_mutation=False,recognition=False,results=results)
    (out/'RESULTS.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    assert language.model_identity()==identity['model_identity'];source_unchanged()
    assert not summary['failed'],summary['failed']
