"""Same registered SQL/HTTP workflow under stable and executable-NLI dispatch.

NLP is retained dependency replay here; actual paired model execution is
separately recorded. No fixture or prediction is promoted to live wardrobe data.
"""
import pytest
import os
from app.application.recommendation import registered_recommendations as dispatch
from tests.test_recommender_quality import (
    mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,
    attribute_api,refinement_api,expanded_api,relative_api,automatic_api,
    everyday_api,release,lifecycle,post,
    test_registered_owned_scope_receipts_history_feedback_and_continuation as exercise_registered)


@pytest.mark.parametrize('profile',['stable_source_v1','active_minilm_v1','active_minilm_v2'])
def test_registered_capture_filtering_feedback_alternatives_history_and_save(mixed,monkeypatch,profile):
    monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true')
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,profile)
    module=dispatch.active()
    monkeypatch.setattr(module,'guarded_propose',module.language.propose)
    monkeypatch.setattr(module,'guarded_document',module.language.document)
    exercise_registered(mixed,monkeypatch)


def test_reviewer_dispatch_does_not_follow_assistant_semantic_activation(monkeypatch):
    from app.application.outfit_review import review_dispatch as review
    before=review.capabilities()
    monkeypatch.setenv(dispatch.SEMANTIC_ENV,'active_minilm_v1')
    assert review.capabilities()==before


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_ACTUAL_MINILM_TEST')!='true',reason='Explicit genuine CPU model/browser authorization and resource admission required')
def test_actual_cpu_minilm_normal_registered_api_and_browser(mixed,monkeypatch,tmp_path,request):
    """Real NLP; controlled registered garments; separate from fashion accuracy."""
    from pathlib import Path
    import json,sys,time,socket,threading,subprocess,shutil,msvcrt
    import psutil,uvicorn
    from app.development.mixed_wardrobe import semantic_model as models
    from app.main import app
    from app.application.outfit_review import review_dispatch
    client,old,profile,ids,email,password=mixed
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE)
    selected_profile=os.getenv('SMART_WARDROBE_ACTUAL_MINILM_PROFILE','active_minilm_v1')
    assert selected_profile in ('active_minilm_v1','active_minilm_v2','occasion_expansion_v1')
    monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,selected_profile)
    if selected_profile=='occasion_expansion_v1':
        from tests.test_occasion_expansion_registered import sports_control
        sports_control(client,ids)
    elif selected_profile=='active_minilm_v2':
        from tests.test_minilm_correction_registered import confirmed_control
        confirmed_control(client,ids)
    module=dispatch.active();evidence=Path(os.environ['SMART_WARDROBE_ACTIVE_MINILM_EVIDENCE'])
    evidence.mkdir(exist_ok=True,parents=True)
    if psutil.virtual_memory().available<8*2**30:pytest.fail('Unchanged 8 GiB genuine model preload floor not met; no model loaded')
    lease=(evidence.parent/'recommender_cpu_validation.lock').open('a+b');lease.seek(0)
    if not lease.read(1):lease.write(b'0');lease.flush()
    lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_NBLCK,1)
    def release():
        if not lease.closed:
            lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_UNLCK,1);lease.close()
    request.addfinalizer(release)
    stop=threading.Event();samples=[];me=psutil.Process()
    def monitor():
        while not stop.wait(.2):samples.append({'time':time.time(),'available_ram_gib':psutil.virtual_memory().available/2**30,
            'rss_gib':me.memory_info().rss/2**30,'cpu_percent':me.cpu_percent()})
    telemetry=threading.Thread(target=monitor,daemon=True);telemetry.start()
    def finish_telemetry():
        stop.set();telemetry.join(timeout=2)
        (evidence/'INTEGRATION_RESOURCES.json').write_text(json.dumps({'samples':samples,'runtime_floor_gib':2,'unsafe_samples':[s for s in samples if s['available_ram_gib']<2]},indent=2))
    request.addfinalizer(finish_telemetry)
    start=time.perf_counter();module._guarded_cpu(lambda:None);load_seconds=time.perf_counter()-start
    assert next(models.load()[2].parameters()).device.type=='cpu'
    assert client.get('/api/v1/recommendations/capabilities').json()['registered_wardrobe']['grammar_version']==module.language.GRAMMAR
    records=[]
    for raw in ["I'm joining a nuptial ceremony as a guest.","I'm gathering with classmates to finish our coursework together.","I'm attending an employment screening as a candidate and I need black trousers."]:
        begin=time.perf_counter();response=post(client,profile,raw)
        (evidence/('API_'+str(len(records))+'.json')).write_text(json.dumps({'raw':raw,'http':response.status_code,'body':response.json(),'seconds':time.perf_counter()-begin},indent=2))
        assert response.status_code==201,response.text
        value=response.json();proof=value['provenance']['registered_wardrobe_selection']
        assert proof['semantic_proposal']['analysis']['context_resolution']['fallback_invoked'] is True
        assert value['score_metadata']['weights']==[{'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
        records.append(value)
    from app.domain.value_objects.request_local_source_codec import unpack_sources
    sources=unpack_sources(records[-1]['provenance']['registered_wardrobe_selection']['catalog']['original']['source_table'])
    snapshots={s['snapshot']['garment_id']:s['snapshot'] for s in sources}
    lower=[snapshots[i['garment_id']] for i in records[-1]['items'] if i['garment_role']=='lower']
    assert lower and all(i['primary_colour']=='black' and i['category']=='trousers' for i in lower)
    if selected_profile=='occasion_expansion_v1':
        from tests.test_occasion_expansion_registered import BANK
        for case in [c for c in BANK['cases'] if c['id'] in ('C01','C02','C03','C04','C05','C06','C07','C14','C15','C16','C17','C18')]:
            begin=time.perf_counter();response=post(client,profile,case['raw']);body=response.json()
            (evidence/('EXPANSION_API_'+case['id']+'.json')).write_text(json.dumps({'raw':case['raw'],'http':response.status_code,'body':body,'seconds':time.perf_counter()-begin},indent=2))
            assert response.status_code==201,response.text
            proof=body['provenance']['registered_wardrobe_selection']
            assert proof['semantic_proposal']['slots']['context']==case['expected_context']
            if case['id']=='C06':assert proof['semantic_proposal']['analysis']['context_resolution']['fallback_invoked'] is True
            if case['id']=='C07':assert ids['Control sporty shorts'] in {i['garment_id'] for i in body['items']}
            records.append(body)
    bad=post(client,profile,"I'm going scuba diving." if selected_profile=='occasion_expansion_v1' else "I'm going to play squash with my friends.")
    assert bad.status_code==422 and bad.json()['outcome']=='UnsupportedRequest'
    role=post(client,profile,"I'm participating in an employment selection conversation.")
    assert role.status_code==422 and role.json()['context_reason']=='semantic_role_clarification'
    before=review_dispatch.capabilities();assert before['request_interpretation_version']=='outfit-review-request-1.2.8'
    assert client.get('/api/v1/chats/'+records[-1]['chat_id'],headers={'X-Wardrobe-Profile-Id':profile}).status_code==200
    if os.getenv('SMART_WARDROBE_ACTUAL_MINILM_BROWSER')=='true':
        run_registered_browser(client,profile,module,evidence,selected_profile)
    (evidence/'ACTUAL_INTEGRATION_SUMMARY.json').write_text(json.dumps({'model_load_seconds':load_seconds,'real_nlp':True,
        'controlled_registered_wardrobe':True,'live_wardrobe_modified':False,'selected_requests':len(records),
        ('unsupported_specialist_sports_refused' if selected_profile=='occasion_expansion_v1' else 'unsupported_sports_refused'):True,'missing_role_clarified':True,'reviewer_capabilities_unchanged':before==review_dispatch.capabilities()},indent=2))
    assert not any(s['available_ram_gib']<2 for s in samples)
    release()


def run_registered_browser(client,profile,module,evidence,selected_profile,*,browser_config='playwright.active-minilm.config.ts'):
    """Owned real browser/server lifecycle; caller labels genuine versus retained NLP."""
    import json,time,socket,threading,subprocess,shutil
    from pathlib import Path
    import psutil,uvicorn
    from app.main import app
    with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',log_level='warning'))
    worker=threading.Thread(target=server.run,daemon=True);worker.start();deadline=time.monotonic()+15
    while not server.started and time.monotonic()<deadline:time.sleep(.05)
    assert server.started
    root=Path(__file__).parents[2];front=root/'frontend'
    log=(evidence/'NEXT.private.log').open('w');browser_port=3103
    # Only start our own server on a free port; never terminate another one.
    with socket.socket() as listener:listener.bind(('127.0.0.1',browser_port))
    child=subprocess.Popen([shutil.which('node.exe'),str(front/'node_modules/next/dist/bin/next'),'dev','--webpack','--hostname','127.0.0.1','--port',str(browser_port)],cwd=front,
        env=os.environ|{'SMART_WARDROBE_BACKEND_URL':f'http://127.0.0.1:{port}','SMART_WARDROBE_BUILD_DIR':'.next-browser-verification'},stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    birth=psutil.Process(child.pid).create_time();auth=evidence/'BROWSER_AUTH.private.json'
    auth.write_text(json.dumps({'api':f'http://127.0.0.1:{port}','site':f'http://127.0.0.1:{browser_port}',
        'token':client.headers['Authorization'].removeprefix('Bearer '),'profile':profile,'semantic_profile':selected_profile,'selection_version':module.VERSION}))
    try:
        import urllib.request
        for _ in range(60):
            if child.poll() is not None:pytest.fail('Owned Next server exited before browser verification')
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{browser_port}/auth',timeout=3) as r:
                    if r.status==200:break
            except OSError:time.sleep(.5)
        result=subprocess.run([shutil.which('npx.cmd'),'playwright','test','--config',browser_config,'--reporter=json'],cwd=front,
            env=os.environ|{'SMART_WARDROBE_ACTIVE_MINILM_BROWSER':str(auth)},capture_output=True,text=True,timeout=240,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        (evidence/'BROWSER_RESULT.json').write_text(result.stdout);(evidence/'BROWSER_STDERR.log').write_text(result.stderr)
        assert result.returncode==0,result.stdout[-7000:]+result.stderr[-1000:]
    finally:
        if psutil.pid_exists(child.pid) and psutil.Process(child.pid).create_time()==birth:
            own=psutil.Process(child.pid);descendants=own.children(recursive=True)
            for descendant in reversed(descendants):
                try:descendant.terminate()
                except psutil.NoSuchProcess:pass
            own.terminate();psutil.wait_procs([own,*descendants],timeout=10)
        server.should_exit=True;worker.join(timeout=15);log.close()
