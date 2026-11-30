"""E18 production-mode route/TTL/transfer controls. No model execution."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from app.api import outfit_review_active_routes as routes
from app.application.outfit_review.active_store import ActiveStore
from app.development.outfit_review_pilot import student1_analysis as flow,student1_runtime as runtime,student1_transfer as transfer
from tests.test_outfit_review_local_pilot import env,body
from tests.test_outfit_review_student1_evidence import source,no_execution
from tests.test_outfit_review_student1_integration import permission,reference

BASE='/api/v1/outfit-reviews/clothes'


def test_unverified_handoff_media_expires_only_with_registered_matching_hashes(active):
    from hashlib import sha256
    from app.development.outfit_review_pilot import analysis
    client,store,_,photo,clock,_=active
    private=store.path('UNIT_ACCOUNT','photos',photo,'student1-extraction/private-execution');private.mkdir(parents=True)
    good=private/'0-mask_png.png';good.write_bytes(b'private mask')
    changed=private/'0-crop_png.png';changed.write_bytes(b'changed crop')
    outside=private.parent.parent/'other.png';outside.write_bytes(b'unrelated')
    capture=private/'unverified-capture.json';capture.write_text('{"unverified":true}')
    value=dict(version='unverified-worker-media-1.0.0',files=[
        dict(name=good.name,sha256=sha256(good.read_bytes()).hexdigest()),
        dict(name=changed.name,sha256='0'*64),
        dict(name='../../other.png',sha256=sha256(outside.read_bytes()).hexdigest())])
    store.save(private/'unverified-media.json',analysis.packed(value))
    clock[0]+=901;store.prune()
    assert not good.exists() and changed.exists() and outside.exists()
    assert capture.read_text()=='{"unverified":true}'


@pytest.fixture
def active(env,source,tmp_path,monkeypatch):
    client,shared,app=env;app.include_router(routes.router,prefix='/api/v1')
    clock=[1000.0];store=ActiveStore(tmp_path/'active',shared,clock=lambda:clock[0],cleanup=False)
    monkeypatch.setattr(routes,'instance',lambda:store)
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','production')
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED','true')
    monkeypatch.setattr(runtime,'available',lambda:True)
    state=dict(calls=0,error=None)
    def worker(png,binding,progress):
        state['calls']+=1;progress('extracting')
        if state['error']:raise state['error']
        capture=deepcopy(source['capture']);capture['binding']=binding
        capture['provenance']=dict(device='cuda:0',integration_version=transfer.VERSION,fixture_only=True)
        row=capture['output']['results'][0]
        row['color']=dict(primary_color='#ff0000',color_palette=[dict(hex='#ff0000',coverage=.7),dict(hex='#000000',coverage=.3)],color_temperature='warm',is_dominant=True)
        row['optional_attributes']=dict(embedding_status='available',embedding=[1.0]+[0.0]*767,
            pattern='plain',fit='regular',fashionpedia_visible_attributes=dict(
                sleeve_length=dict(value='wrist-length',confidence=.72),neckline=dict(value='crew (neck)',confidence=.81)))
        return dict(capture=capture,media=deepcopy(source['media']),metrics=dict(fixture_only=True,device='cuda:0'))
    monkeypatch.setattr(flow,'extractor',lambda:worker)
    photo=client.post(BASE+'/photos',files={'file':('cpu.png',source['image'],'image/png')},data={'permission':'true'}).json()['id']
    yield client,store,shared,photo,clock,state
    store.close()


def extract(active):
    client,_,_,photo,_,_=active
    response=client.post(f'{BASE}/photos/{photo}/extract',json=permission())
    assert response.status_code==200,response.text
    return response.json()


def test_normal_desktop_mode_uses_same_authenticated_route_and_confirmation(active,monkeypatch):
    from app.application.outfit_review import student1_review_execution as policy
    client,store,_,photo,_,state=active
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','development');monkeypatch.setenv(policy.ENVIRONMENT,policy.PROFILE)
    worker=flow.extractor();contexts=[]
    class Runner:
        def __init__(self,*,review_evidence):contexts.append(review_evidence)
        def __call__(self,*args):return worker(*args)
    monkeypatch.setattr(runtime,'Student1Extractor',Runner)
    cap=client.get(BASE+'/capabilities').json();assert cap['extraction_admission_profile']==policy.PROFILE
    request={**permission(),'desktop_activity_permitted':True}
    response=client.post(f'{BASE}/photos/{photo}/extract',json=request)
    assert response.status_code==200,response.text
    result=response.json();assert result['state']=='review_needed' and state['calls']==1
    assert contexts==[flow.folder(store,'UNIT_ACCOUNT',photo)/'private-execution']
    receipt=flow.analysis.read(store,flow.folder(store,'UNIT_ACCOUNT',photo)/'attempt.json')
    assert receipt['admission_profile']==policy.PROFILE
    assert client.post(f'{BASE}/photos/{photo}/extract',json=request).json()['capture_sha256']==result['capture_sha256']
    assert state['calls']==1
    data=body();data['student1_source']=reference(result);data['garments'][0]['id']='student1-1'
    evaluated=client.post(f'{BASE}/photos/{photo}/evaluate',json=data)
    assert evaluated.status_code==200,evaluated.text
    assert evaluated.json()['analysis_provenance']['source']=='Student 1 extraction'


def test_desktop_permission_cannot_enable_profile_or_consume_attempt_when_disabled(active):
    client,store,_,photo,_,state=active
    response=client.post(f'{BASE}/photos/{photo}/extract',json={**permission(),'desktop_activity_permitted':True})
    assert response.status_code==409 and state['calls']==0
    assert not (flow.folder(store,'UNIT_ACCOUNT',photo)/'attempt.json').exists()


def test_authenticated_cancel_preserves_attempt_and_cannot_target_other_owner(active,monkeypatch):
    from app.application.outfit_review import student1_review_execution as policy
    from app.infrastructure import security
    client,store,_,photo,_,state=active
    path=flow.folder(store,'UNIT_ACCOUNT',photo);request='e'*32
    record=dict(request_id=request,binding=flow.binding_for('UNIT_ACCOUNT',photo,store.photo('UNIT_ACCOUNT',photo)),admission_profile=policy.PROFILE)
    store.save(path/'attempt.json',flow.analysis.packed(record))
    calls=[];monkeypatch.setattr(policy,'cancel',lambda destination:calls.append(destination))
    before=(path/'attempt.json').read_bytes()
    endpoint=f'{BASE}/photos/{photo}/extraction/{request}/cancel'
    client.headers['Authorization']='Bearer '+security.issue_access_token('OTHER_ACCOUNT')
    assert client.post(endpoint).status_code==404 and not calls
    client.headers['Authorization']='Bearer '+security.issue_access_token('UNIT_ACCOUNT')
    assert client.post(endpoint).json()['state']=='cancelling'
    assert calls==[path/'private-execution'] and (path/'cancel-request.json').exists()
    assert (path/'attempt.json').read_bytes()==before and state['calls']==0


def test_current_complete_attributes_original_colours_and_confirmed_feedback(active):
    client,store,_,photo,clock,state=active;result=extract(active)
    garment=result['proposals']['garments'][0];support=result['proposals']['supporting'][0]
    assert support['source_pixel_palette'] is None  # Never recalculate Student 1 colour output.
    assert support['extracted_palette']['palette']==[dict(hex='#ff0000',percentage=.7),dict(hex='#000000',percentage=.3)]
    assert garment['colours']['state']=='unknown' and garment['style']['state']=='unknown'
    assert garment['pattern']==dict(state='observed',values=['plain'])
    assert garment['sleeve_length']==dict(state='uncertain',values=['short','long'])
    assert support['unmapped_attributes']['fit']=='regular'
    assert len(support['unmapped_attributes']['embedding'])==768
    data=body();data.update(goal='Does my sporty outfit suit volleyball?',occasion='Playing volleyball',requirements='',palette_goal='not_requested',style_goal='not_requested')
    top={k:v for k,v in garment.items() if k in ('id','category','role','colours','pattern','style','sleeve_length','sleeve_state')}
    top.update(category='jersey',style=dict(state='observed',values=['sporty']),sleeve_length=dict(state='observed',values=['short']))
    shorts=deepcopy(top);shorts.update(id='manual-shorts',category='shorts',role='lower',sleeve_length=dict(state='unknown',values=[]))
    data.update(garments=[top,shorts],student1_source=reference(result),
        occasion_review=dict(intended_style='sporty',requirements_state='none_known',dress_code=None,confirmed=True,
            goal_text=data['goal'],occasion_text=data['occasion'],requirements_text=''))
    response=client.post(f'{BASE}/photos/{photo}/evaluate',json=data)
    assert response.status_code==200,response.text
    value=response.json()
    assert value['confirmed_garment_details'][0]['sleeve_length']['values']==['short']
    assert value['analysis_provenance']['field_provenance']['student1-1.sleeve_length']=='authenticated_user_declaration_not_model_verified'
    assert [g['category'] for g in value['occasion_feedback']['assessment']['inventory']]==['jersey','shorts']
    assert state['calls']==1 and value['expires_in_seconds']==store.TTL
    assert client.post(f'{BASE}/photos/{photo}/evaluate',json=data).json()==value
    history=client.get(BASE+'/history').json()['items']
    assert len(history)==1 and history[0]['photo_id']==photo and history[0]['result']['occasion_feedback']==value['occasion_feedback']


def test_polling_does_not_renew_expired_media_and_saved_facts_survive(active):
    client,store,_,photo,clock,_=active;result=extract(active)
    lease_path=store.path('UNIT_ACCOUNT','photos',photo,'session.json')
    before=json.loads(lease_path.read_text())['expires_at'];clock[0]+=100
    response=client.get(f'{BASE}/photos/{photo}/extraction/{"e"*32}')
    assert response.status_code==200 and response.json()['expires_in_seconds']==800
    assert json.loads(lease_path.read_text())['expires_at']==before
    root=store.path('UNIT_ACCOUNT','photos',photo)
    extra=root/'unrelated-owner-note.png';extra.write_bytes(b'NEVER_DELETE_BY_PREFIX')
    clock[0]+=801;store.prune()
    assert not (root/'image.png').exists() and not (root/'student1-extraction/0-mask_png.png').exists()
    assert extra.read_bytes()==b'NEVER_DELETE_BY_PREFIX'
    assert (root/'student1-extraction/result.json').exists()
    assert client.get(f'{BASE}/photos/{photo}').status_code==410
    assert client.post(f'{BASE}/photos/{photo}/extract',json=permission()).status_code==410
    assert json.loads(lease_path.read_text())['expires_at']==before


def test_active_mode_authentication_source_failure_and_formal_isolation(active):
    client,store,shared,photo,clock,state=active
    cap=client.get(BASE+'/capabilities').json()
    assert cap['enabled'] and cap['automatic_recognition']=='student1_only' and not cap['analysis_enabled']
    state['error']=RuntimeError('Available RAM below8GiB')
    assert extract(active)['state']=='failed'
    assert client.post(f'{BASE}/photos/{photo}/evaluate',json=body()).status_code==200
    assert client.post(f'{BASE}/photos/{photo}/evaluate',json=body('formal')).status_code==422
    assert client.post(f'{BASE}/photos/{photo}/analyze',json={}).status_code==404
    assert client.get('/api/v1/outfit-review-pilot/capabilities').status_code==404
    from app.infrastructure import security
    client.headers['Authorization']='Bearer '+security.issue_access_token('OTHER_ACCOUNT')
    assert client.get(f'{BASE}/photos/{photo}').status_code==404
    del client.headers['Authorization']
    assert client.get(BASE+'/history').status_code==401


@pytest.mark.parametrize('reason',[
    'Preflight stop: GPU activity monitor ended',
    'Preflight stop: Cannot establish backend/job state: Owned process exited during identity verification',
])
def test_saved_monitor_or_ownership_failure_is_recovered_without_retry_or_private_diagnostics(active,reason):
    client,store,_,photo,_,state=active
    failure=RuntimeError(reason)
    failure.extraction_diagnostics=dict(stage='initial_safety_admission',worker_spawned=False,
        model_loading_permitted=False,private='PRIVATE_MONITOR_PATH_TOKEN',helpers_at_stop={'pid':424242})
    state['error']=failure
    first=extract(active)
    assert first['state']=='failed' and first['error']['reason']==reason
    path=store.path('UNIT_ACCOUNT','photos',photo)/'student1-extraction/result.json'
    original=path.read_bytes()
    assert b'PRIVATE_MONITOR_PATH_TOKEN' in original
    saved=client.get(f'{BASE}/photos/{photo}/extraction').json()
    assert saved['state']=='failed' and saved['error']['reason']==reason
    assert 'PRIVATE_MONITOR_PATH_TOKEN' not in json.dumps(saved) and '424242' not in json.dumps(saved)
    assert extract(active)['error']['reason']==reason and state['calls']==1
    different=permission();different['request_id']='b'*32
    assert client.post(f'{BASE}/photos/{photo}/extract',json=different).status_code==409
    assert path.read_bytes()==original and state['calls']==1


def test_shared_formal_photo_cannot_become_active_automatic_source(active):
    client,store,shared,photo,_,state=active
    meta=store.photo('UNIT_ACCOUNT',photo)
    shared.mark('UNIT_ACCOUNT',meta,'formal','REAL-DEV-01')
    response=client.post(f'{BASE}/photos/{photo}/extract',json=permission())
    assert response.status_code==409 and state['calls']==0


def test_configured_worker_has_no_forced_device_threads_or_missing_head_substitution():
    from app.development.outfit_review_pilot import student1_worker
    text=Path(student1_worker.__file__).read_text(encoding='utf-8')
    assert "model.to('cpu')" not in text and 'set_num_threads' not in text and 'setNumThreads' not in text
    assert 'get_attribute_adapter()' in text and 'optional_attributes' in text
    assert 'pipeline.process(str(image), save_dir=None, include_media=True)' in text


@pytest.mark.parametrize('raw,expected',[('stripe','striped'),('check','checked'),('abstract',None),('letters, numbers',None),(None,None)])
def test_exact_label_mapping_never_fabricates_patterns(raw,expected):
    value=transfer.fact(raw,'pattern')
    assert value==dict(state='observed',values=[expected]) if expected else value==dict(state='unknown',values=[])


def test_external_context_presence_is_not_activity_and_single_zero_is_not_admission(monkeypatch):
    import psutil
    from types import SimpleNamespace
    from app.application.outfit_review.guard import Policy,QUIET
    monkeypatch.setattr(psutil,'process_iter',lambda *args:[])
    monkeypatch.setattr(psutil,'Process',lambda pid:SimpleNamespace(create_time=lambda:12.0))
    monkeypatch.setattr(runtime.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout='991\n'))
    assert runtime.competing_workers(None,set())=={991:12.0}
    policy=Policy();assert policy.activity(True,0) is None and policy.quiet<QUIET
    for _ in range(QUIET-1):assert policy.activity(True,0) is None
    assert policy.quiet==QUIET
    assert policy.activity(True,1) is None
    assert policy.activity(True,1) is not None and policy.quiet==0
    assert Policy().activity(False,0) is not None


def test_external_activity_requires_complete_fresh_engine_coverage():
    from app.application.outfit_review.guard import measured_activity,STALE
    expected={11,991}
    record=dict(version='gpu-engine-activity-1.1.0',global_valid=True,global_counter_count=3,
        time=100,requested_ids=[11,991],observed_gpu_pids=[991],counter_count=1,
        samples=[dict(instance='pid_991_luid_0_engtype_Compute',status=0,percent=2.5)])
    assert measured_activity(record,expected,100)==(True,2.5)
    for changes in (dict(requested_ids=[11]),dict(global_valid=False),dict(counter_count=0),dict(time=100-STALE),dict(samples=[])):
        assert measured_activity({**record,**changes},expected,100)[0] is False
    idle={**record,'observed_gpu_pids':[],'counter_count':0,'samples':[]}
    assert measured_activity(idle,expected,100)==(True,0)


def test_external_identity_discovery_failure_is_never_idle(monkeypatch):
    import psutil
    from types import SimpleNamespace
    monkeypatch.setattr(psutil,'process_iter',lambda *args:[])
    monkeypatch.setattr(runtime.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout='991\n'))
    def denied(pid):raise psutil.AccessDenied(pid)
    monkeypatch.setattr(psutil,'Process',denied)
    with pytest.raises(RuntimeError,match='identity'):runtime.competing_workers(None,set())


def test_source_tampering_never_reaches_active_evaluation(active):
    client,store,_,photo,_,state=active;result=extract(active)
    path=flow.folder(store,'UNIT_ACCOUNT',photo)/'0-crop_png.png'
    path.write_bytes(b'CHANGED_MEDIA')
    data=body();data['student1_source']=reference(result)
    response=client.post(f'{BASE}/photos/{photo}/evaluate',json=data)
    assert response.status_code in (409,422)
    assert client.get(BASE+'/history').json()['items']==[] and state['calls']==1


def test_saved_history_survives_photo_cleanup_and_invalid_evaluation_preserves_source(active):
    client,store,_,photo,clock,_=active
    data=body();data['manual_confirmed']=False
    assert client.post(f'{BASE}/photos/{photo}/evaluate',json=data).status_code==422
    assert client.get(f'{BASE}/photos/{photo}').status_code==200
    data['manual_confirmed']=True
    response=client.post(f'{BASE}/photos/{photo}/evaluate',json=data)
    assert response.status_code==200,response.text
    original=response.json();clock[0]+=901;store.prune()
    assert client.get(f'{BASE}/photos/{photo}').status_code==410
    history=client.get(BASE+'/history').json()['items']
    assert len(history)==1 and history[0]['result']['baseline']==original['baseline']
    assert history[0]['result']['candidate']==original['candidate']
