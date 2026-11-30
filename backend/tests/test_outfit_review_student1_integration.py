"""Disposable HTTP and owned-worker doubles. No detection/model execution."""
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from threading import RLock
import sys
import os

import pytest

from app.development.outfit_review_pilot import student1_analysis as flow, student1_runtime as runtime, student1_worker
from app.development.outfit_review_pilot.student1_evidence import digest
from tests.test_outfit_review_local_pilot import env, body, evaluate
from tests.test_outfit_review_student1_evidence import source, no_execution


def permission(**changes):
    return dict(mode='quick',request_id='e'*32,execution_permitted=True,games_closed=True,jobs_idle=True,
        real_photo_confirmed=True,initial_draft=[],initial_layers=[],**changes)


@pytest.fixture
def connected(env,source,monkeypatch):
    client,store,_=env
    photo=client.post('/api/v1/outfit-review-pilot/photos',files={'file':('cpu.png',source['image'],'image/png')},data={'permission':'true'}).json()['id']
    state=dict(calls=0,error=None,tamper=None)
    def fake_extract(png,binding,progress):
        state['calls']+=1
        progress('extracting')
        if state['error']:raise state['error']
        capture=deepcopy(source['capture']);capture['binding']=binding
        capture['provenance']=dict(device='cpu',run_id='CPU_DOUBLE_NOT_INFERENCE')
        media=deepcopy(source['media'])
        if state['tamper']:state['tamper'](capture,media)
        return dict(capture=capture,media=media,metrics=dict(device='cpu',fixture_only=True))
    monkeypatch.setattr(flow,'available',lambda:True)
    monkeypatch.setattr(flow,'extractor',lambda:fake_extract)
    return client,store,photo,state


def start(connected,**changes):
    client,_,photo,_=connected
    return client.post(f'/api/v1/outfit-review-pilot/photos/{photo}/extract',json=permission(**changes))


def reference(result,decision='keep'):
    return dict(request_id=result['binding']['request_id'],capture_sha256=result['capture_sha256'],reviewed=True,
        garment_reviews=[dict(id=g['id'],decision=decision) for g in result['proposals']['garments']])


def test_extraction_user_corrections_additions_and_occasion_feedback_are_connected(connected):
    client,store,photo,state=connected
    result=start(connected).json()
    assert result['state']=='review_needed'
    g=result['proposals']['garments'][0]
    assert g['category']=='top' and g['colours']['state']=='unknown' and not g['confirmed']
    assert {(p['hex'],p['percentage']) for p in result['proposals']['supporting'][0]['source_pixel_palette']['palette']}=={('#000000',.5),('#ff0000',.5)}
    for kind in ('crop','overlay'):
        response=client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction/{"e"*32}/items/student1-1/{kind}')
        assert response.status_code==200 and response.content.startswith(b'\x89PNG')
    data=body();data.update(goal='Does this sporty outfit suit volleyball?',occasion='Playing volleyball',requirements='',palette_goal='not_requested',style_goal='not_requested')
    top={k:deepcopy(g[k]) for k in ('id','category','role','colours','pattern','style')}
    top.update(category='jersey',colours=dict(state='observed',values=['red','black']),style=dict(state='observed',values=['sporty']))
    shorts=deepcopy(top);shorts.update(id='manual-shorts',category='shorts',role='lower',colours=dict(state='observed',values=['black']))
    socks=deepcopy(shorts);socks.update(id='manual-socks',category='socks',role='hosiery',colours=dict(state='unknown',values=[]))
    data.update(garments=[top,shorts,socks],student1_source=reference(result),
        occasion_review=dict(intended_style='sporty',requirements_state='none_known',dress_code=None,confirmed=True,
            goal_text=data['goal'],occasion_text=data['occasion'],requirements_text=''))
    response=evaluate(client,photo,data);assert response.status_code==200,response.text
    review=response.json()
    assert [g['category'] for g in review['occasion_feedback']['assessment']['inventory']]==['jersey','shorts','socks']
    assert review['analysis_provenance']['person_association']=='authenticated_user_assertion_not_detector_verification'
    assert review['analysis_provenance']['manual_additions']==['manual-shorts','manual-socks']
    assert review['analysis_provenance']['field_provenance']['student1-1.colours']=='authenticated_user_declaration_not_model_verified'
    assert review['occasion_feedback']['assessment']['typed_occasion']['dress_code'] is None
    assert evaluate(client,photo,data).json()==review and state['calls']==1
    assert start(connected).json()['capture_sha256']==result['capture_sha256'] and state['calls']==1
    assert client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction').json()['capture_sha256']==result['capture_sha256']


@pytest.mark.parametrize('flag',['execution_permitted','games_closed','jobs_idle','real_photo_confirmed'])
def test_fresh_explicit_permission_required(connected,flag):
    client,store,photo,state=connected;request=permission();request[flag]=False
    response=client.post(f'/api/v1/outfit-review-pilot/photos/{photo}/extract',json=request)
    assert response.status_code==422 and state['calls']==0 and not (flow.folder(store,'UNIT_ACCOUNT',photo)/'attempt.json').exists()


@pytest.mark.parametrize('decision',['wrong_person','false_detection','duplicate','removed_by_user'])
def test_rejected_garment_cannot_silently_reach_confirmed_inventory(connected,decision):
    client,_,photo,_=connected;result=start(connected).json();data=body()
    data['garments'][0]['id']='student1-1';data['student1_source']=reference(result,decision)
    assert evaluate(client,photo,data).status_code==422
    data['garments'][0]['id']='manual1'
    response=evaluate(client,photo,data);assert response.status_code==200,response.text
    assert response.json()['analysis_provenance']['garment_reviews'][0]['decision']==decision


@pytest.mark.parametrize('change',['missing_reviews','duplicate_reviews','wrong_hash','both_sources','invented_source_id'])
def test_exact_source_and_complete_identity_review_are_mandatory(connected,change):
    client,_,photo,_=connected;result=start(connected).json();data=body();data['student1_source']=reference(result)
    data['garments'][0]['id']='student1-1'
    if change=='missing_reviews':data['student1_source']['garment_reviews']=[]
    if change=='duplicate_reviews':data['student1_source']['garment_reviews']*=2
    if change=='wrong_hash':data['student1_source']['capture_sha256']='0'*64
    if change=='both_sources':data['analysis_source']=dict(request_id='a'*32,observation_sha256='d'*64,reviewed=True)
    if change=='invented_source_id':data['garments'].append({**data['garments'][0],'id':'student1-99'})
    assert evaluate(client,photo,data).status_code in (409,422)


def test_failed_resource_check_preserves_manual_feedback_and_never_retries(connected):
    client,store,photo,state=connected;state['error']=RuntimeError('Preload available RAM below8GiB; model not started')
    result=start(connected).json();assert result['state']=='failed' and 'below8GiB' in result['error']['reason']
    assert evaluate(client,photo,body()).status_code==200
    assert start(connected).json()['state']=='failed' and state['calls']==1
    different=permission();different['request_id']='f'*32
    assert client.post(f'/api/v1/outfit-review-pilot/photos/{photo}/extract',json=different).status_code==409
    assert state['calls']==1


@pytest.mark.parametrize('tamper',['mask','image','owner','formal','production','disabled'])
def test_source_and_mode_isolation(connected,monkeypatch,tamper):
    client,store,photo,state=connected
    if tamper=='production':monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','production')
    if tamper=='disabled':monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED','false')
    if tamper=='formal':
        r=client.post(f'/api/v1/outfit-review-pilot/photos/{photo}/extract',json={**permission(),'mode':'formal'})
        assert r.status_code==422 and state['calls']==0;return
    if tamper=='owner':
        from app.infrastructure import security
        client.headers['Authorization']='Bearer '+security.issue_access_token('OTHER_ACCOUNT')
    if tamper=='mask':state['tamper']=lambda capture,media:media[0].update(mask_png=b'wrong')
    if tamper=='image':store.path('UNIT_ACCOUNT','photos',photo,'image.png').write_bytes(b'replaced')
    response=start(connected)
    if tamper=='mask':assert response.json()['state']=='failed' and state['calls']==1
    else:assert response.status_code in (404,409,503) and state['calls']==0


def test_pending_or_completed_extraction_cannot_be_omitted_or_promoted_to_formal(connected):
    client,store,photo,_=connected;result=start(connected).json()
    assert evaluate(client,photo,body()).status_code==422
    data=body('formal');data['student1_source']=reference(result)
    assert evaluate(client,photo,data).status_code==422
    response=client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction/{"e"*32}')
    assert response.status_code==200
    mask=flow.folder(store,'UNIT_ACCOUNT',photo)/'0-mask_png.png';mask.write_bytes(b'changed')
    assert client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction/{"e"*32}').status_code in (409,422)


def test_duplicate_mask_can_be_reviewed_but_not_confirmed_as_two_garments(connected):
    client,_,photo,state=connected
    def duplicate(capture,media):
        capture['output']['results'].append(deepcopy(capture['output']['results'][0]))
        capture['output']['num_garments']=2;media.append(deepcopy(media[0]))
    state['tamper']=duplicate
    result=start(connected).json();assert result['state']=='review_needed' and len(result['proposals']['garments'])==2
    data=body();data['student1_source']=reference(result)
    data['garments'][0]['id']='student1-1';data['garments'][1]['id']='student1-2'
    assert evaluate(client,photo,data).status_code==422
    data['student1_source']['garment_reviews'][1]['decision']='duplicate'
    data['garments'][1]['id']='manual-lower'
    response=evaluate(client,photo,data);assert response.status_code==200,response.text
    assert len(response.json()['analysis_provenance']['original_proposals'])==2


def test_concurrent_qwen_analysis_blocks_extraction_before_receipt_or_worker(connected):
    from app.development.outfit_review_pilot import analysis
    _,store,photo,state=connected
    with analysis.LOCK:
        assert start(connected).status_code==409
    assert state['calls']==0 and not (flow.folder(store,'UNIT_ACCOUNT',photo)/'attempt.json').exists()


def test_photo_replacement_during_worker_preserves_rejected_capture_without_publishing(connected):
    client,store,photo,state=connected
    def changed(capture,media):store.path('UNIT_ACCOUNT','photos',photo,'image.png').write_bytes(b'REPLACED_CPU_FIXTURE')
    state['tamper']=changed
    assert start(connected).status_code==409
    path=flow.folder(store,'UNIT_ACCOUNT',photo)
    assert (path/'rejected-result.json').exists() and not (path/'result.json').exists()


def test_original_upload_identity_is_retained_and_revalidated_not_only_decoded_png(connected):
    client,store,photo,_=connected;result=start(connected).json()
    path=store.path('UNIT_ACCOUNT','photos',photo,'source.json');meta=json.loads(path.read_text())
    assert result['binding']['original_sha256']==meta['original_sha256']
    meta['original_sha256']='f'*64;path.write_text(json.dumps(meta))
    assert client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction/{"e"*32}').status_code==409


def test_unknown_category_and_role_are_not_recorded_as_confirmed_attributes(connected):
    _,store,photo,_=connected;result=start(connected).json();data=body()
    data['student1_source']=reference(result)
    data['garments'][0].update(id='student1-1',category='unknown',role='unknown')
    proof=flow.confirmation(store,'UNIT_ACCOUNT',photo,data)
    assert proof['field_provenance']['student1-1.category']=='unknown_or_uncertain'
    assert proof['field_provenance']['student1-1.role']=='unknown_or_uncertain'


def test_worker_never_imports_models_before_valid_parent_permit(tmp_path,monkeypatch):
    (tmp_path/'request.json').write_text(json.dumps(dict(permit='server-secret')))
    monkeypatch.setattr(sys,'stdin',StringIO('wrong\n'))
    with pytest.raises(ValueError,match='permit'):student1_worker.main(tmp_path)
    stages=[json.loads(line) for line in (tmp_path/'execution-stage.jsonl').read_text().splitlines()]
    assert [row['stage'] for row in stages]==['awaiting_parent_permit']
    assert stages[0]['pid']==os.getpid()


@pytest.mark.parametrize('failure',['none','admission','fresh_pre_spawn','fresh_pre_permit','context_before_spawn','runtime_context','ownership','resume','timeout','worker_exit','validation','late_guard','ack_timeout'])
@pytest.mark.parametrize('mode',['normal','desktop','review'])
def test_owned_runner_admission_permit_cleanup_and_no_retry(tmp_path,source,monkeypatch,failure,mode):
    from app.application.outfit_review import guard,windows_job
    events=[]
    class Owned:
        def __enter__(self):events.append('job_open');return self
        def attach(self,pid):
            events.append('attach')
            if failure=='ownership':raise RuntimeError('Ownership denied')
        def resume(self,pid):
            events.append('resume')
            if failure=='resume':raise RuntimeError('Thread ownership denied')
        def __exit__(self,*args):events.append('job_close')
    class Guard:
        def __init__(self,*args,**kwargs):self.lock=RLock();self.count=0
        @classmethod
        def for_student1_desktop(cls,*args,**kwargs):
            from app.application.outfit_review.runtime import LOCAL_LOCK
            from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
            assert LOCAL_LOCK.locked() and _GPU_LOCK.locked()
            events.append('actual_backend_locks')
            return cls(*args,**kwargs)
        @classmethod
        def for_student1_review(cls,*args,**kwargs):
            assert args[2].binding['model_sha256']==runtime.WEIGHTS_SHA
            return cls.for_student1_desktop(*args,**kwargs)
        def __enter__(self):events.append('guard_open');return self
        def preflight(self):
            self.count+=1;events.append('preflight')
            if (failure=='admission' or failure=='fresh_pre_spawn' and self.count==2
                    or failure=='fresh_pre_permit' and self.count==3):raise RuntimeError('RAM admission refused')
            return dict(available_ram_gib=9)
        def safe(self):events.append('safe')
        def attach(self,proc):events.append('guard_attach')
        def diagnostics(self):return dict(activity=[dict(sample_time=100,peak_percent=.8,scope='external')],jobs=[dict(counts={'processing_jobs':0})])
        def __exit__(self,*args):
            events.append('guard_close')
            if failure=='late_guard':self.unsafe=dict(reason='Late monitor refusal')
    class Proc:
        pid=424242;returncode=None
        def __init__(self,command,**kwargs):
            events.append('spawn');self.folder=Path(command[-1]);self.stdin=self
            assert kwargs['env'].get('CUDA_VISIBLE_DEVICES')==os.environ.get('CUDA_VISIBLE_DEVICES') and kwargs['cwd']==runtime.BACKEND
            assert kwargs['env'].get('OMP_NUM_THREADS')==os.environ.get('OMP_NUM_THREADS')
            assert kwargs['env']['YOLO_OFFLINE']=='true' and kwargs['env']['YOLO_AUTOINSTALL']=='false'
            assert kwargs['creationflags']==0x08000004
        def write(self,text):
            request=json.loads((self.folder/'request.json').read_text())
            if text.strip()==request['permit']+'-result-accepted':
                assert events.index('guard_close')<len(events) and failure in ('none','ack_timeout')
                events.append('ack');self.returncode=None if failure=='ack_timeout' else 0;return
            events.append('permit');assert events.index('attach')<events.index('resume')<events.index('permit')
            assert text.strip()==request['permit']
            if failure in ('timeout','runtime_context'):return
            if failure=='worker_exit':self.returncode=1;return
            capture=deepcopy(source['capture']);capture['binding']=request['binding'];capture['provenance']=dict(device='cpu',
                run_id=request['run_id'],source_files=request['source_files'],weights_sha256=request['binding']['model_sha256'])
            if failure=='validation':capture['provenance']['weights_sha256']='0'*64
            (self.folder/'capture.json').write_text(json.dumps(capture))
            for index,files in enumerate(source['media']):
                for key,value in files.items():(self.folder/f'{index}-{key}.png').write_bytes(value)
        closed=False
        def flush(self):events.append('flush')
        def close(self):self.closed=True
        def poll(self):return None if failure in ('timeout','runtime_context') and 'terminated' not in events else self.returncode
        def terminate(self):events.append('terminated');self.returncode=-1
        def wait(self,timeout):
            events.append('wait')
            if failure=='ack_timeout' and events.count('wait')==1:raise runtime.subprocess.TimeoutExpired('private-worker-command',timeout)
            return self.returncode
        def kill(self):events.append('kill');self.returncode=-1
    monkeypatch.setattr(runtime,'available',lambda:True)
    def competing(*args,**kwargs):
        events.append('worker_check');count=events.count('worker_check')
        changed=(failure=='context_before_spawn' and count>=3 or failure=='runtime_context' and count>=4)
        return {99:2.0} if changed else {}
    monkeypatch.setattr(runtime,'competing_workers',competing)
    monkeypatch.setattr(guard,'Guard',Guard);monkeypatch.setattr(guard,'discover_backend',lambda:dict(pid=1))
    monkeypatch.setattr(windows_job,'OwnedJob',Owned)
    monkeypatch.setattr(runtime.subprocess,'Popen',Proc)
    monkeypatch.setattr(runtime,'execution_lease',lambda:Owned())
    from app.application.outfit_review import student1_review_execution
    class Review:
        def __init__(self,binding,destination):
            from app.application.outfit_review.runtime import LOCAL_LOCK
            from app.infrastructure.ai.gpu_runtime import _GPU_LOCK
            assert LOCAL_LOCK.locked() and _GPU_LOCK.locked()
            self.binding=binding;events.append('review_scope')
        def release(self):events.append('review_release')
        def retain_final_stage(self,folder):events.append('final_stage_retained')
    monkeypatch.setattr(student1_review_execution,'ReviewRun',Review)
    runner=runtime.Student1Extractor(experiment=object() if mode=='desktop' else None,
        review_evidence=tmp_path/'private' if mode=='review' else None)
    model=tmp_path/'model';model.write_bytes(b'CPU_MODEL_PLACEHOLDER_NEVER_LOADED')
    monkeypatch.setattr(runtime,'MODEL',model);monkeypatch.setattr(runtime,'WEIGHTS_SHA',sha256(model.read_bytes()).hexdigest())
    binding={**source['binding'],'model_sha256':runtime.WEIGHTS_SHA}
    if failure in ('timeout','runtime_context'):
        tick=iter(range(0,10000,200 if failure=='timeout' else 2));monkeypatch.setattr(runtime.time,'monotonic',lambda:next(tick))
    if failure=='none':
        value=runner(source['image'],binding,lambda stage:events.append(stage))
        assert value['capture']['provenance']['device']=='cpu' and value['metrics']['device']=='cpu'
    else:
        with pytest.raises((RuntimeError,TimeoutError,ValueError)) as stopped:runner(source['image'],binding,lambda stage:None)
        assert stopped.value.extraction_diagnostics['backend_identity']==dict(pid=1)
        assert 'external_gpu_contexts' in stopped.value.extraction_diagnostics
        diagnostic=stopped.value.extraction_diagnostics
        assert diagnostic['guard']['activity'][0]['sample_time']==100
        assert diagnostic['worker_spawned']==(failure not in ('admission','fresh_pre_spawn','context_before_spawn'))
        assert diagnostic['model_loading_permitted']==(failure in ('timeout','worker_exit','runtime_context','validation','late_guard','ack_timeout'))
        assert diagnostic['inference_began'] is (None if failure in ('timeout','worker_exit','runtime_context','validation','late_guard','ack_timeout') else False)
        assert diagnostic['stage']=={'admission':'initial_safety_admission','fresh_pre_spawn':'pre_spawn_safety_admission',
            'fresh_pre_permit':'pre_permit_safety_admission','context_before_spawn':'pre_spawn_safety_admission','runtime_context':'permitted_extraction',
            'ownership':'worker_ownership','resume':'worker_ownership','timeout':'permitted_extraction','worker_exit':'permitted_extraction','validation':'permitted_extraction','late_guard':'worker_result_acknowledgement','ack_timeout':'worker_result_acknowledgement'}[failure]
        if failure=='ack_timeout':assert 'private-worker-command' not in str(stopped.value)
    assert events.count('spawn')==(0 if failure in ('admission','fresh_pre_spawn','context_before_spawn') else 1)
    if failure in ('admission','fresh_pre_spawn','fresh_pre_permit','context_before_spawn','ownership','resume'):assert 'permit' not in events
    assert events.count('job_open')==events.count('job_close') and 'guard_close' in events
    if 'spawn' in events:assert 'wait' in events
    assert events.count('review_scope')==events.count('review_release')==(1 if mode=='review' else 0)
    assert ('ack' in events)==(failure in ('none','ack_timeout'))
    assert events.count('guard_close')==1


@pytest.mark.parametrize('inventory,allowed', [('',True),('123\n',True),('987\n',False),('N/A\n',False)])
def test_unknown_compute_context_or_unreliable_inventory_refuses_without_inference(monkeypatch,inventory,allowed):
    import psutil
    from types import SimpleNamespace
    monkeypatch.setattr(psutil,'process_iter',lambda fields:[])
    monkeypatch.setattr(runtime.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout=inventory))
    if allowed:runtime.competing_workers(None,{123})
    else:
        with pytest.raises(RuntimeError):runtime.competing_workers(None,{123})


def test_existing_exclusive_lease_is_never_deleted_or_reused(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'gettempdir',lambda:str(tmp_path))
    path=tmp_path/'SmartWardrobe/qwen35-evaluation.lock';path.parent.mkdir();path.write_text('OTHER_OWNER')
    with pytest.raises(FileExistsError):
        with runtime.execution_lease():raise AssertionError('Must not execute')
    assert path.read_text()=='OTHER_OWNER'


def test_owned_lease_releases_on_failure_and_never_unlinks_a_replacement(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'gettempdir',lambda:str(tmp_path))
    path=tmp_path/'SmartWardrobe/qwen35-evaluation.lock'
    with pytest.raises(ValueError,match='test failure'):
        with runtime.execution_lease():
            assert json.loads(path.read_text())['pid']==os.getpid()
            raise ValueError('test failure')
    assert not path.exists()
    with pytest.raises(RuntimeError,match='ownership changed'):
        with runtime.execution_lease():path.write_text('REPLACEMENT_OWNER')
    assert path.read_text()=='REPLACEMENT_OWNER'


@pytest.mark.parametrize('kind',['crop','overlay'])
def test_served_media_rechecks_held_bytes_after_status_validation(connected,monkeypatch,kind):
    client,store,photo,_=connected;view=start(connected).json()
    monkeypatch.setattr(flow,'status',lambda *args:view)
    filename='0-crop_png.png' if kind=='crop' else '0-mask_png.png'
    (flow.folder(store,'UNIT_ACCOUNT',photo)/filename).write_bytes(b'CHANGED_AFTER_VALIDATION')
    response=client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction/{"e"*32}/items/student1-1/{kind}')
    assert response.status_code==409


def test_unknown_python_identity_and_existing_model_worker_fail_closed(monkeypatch):
    import psutil
    from types import SimpleNamespace
    for name,cmd in [('python.exe',None),('llama-server.exe',[])]:
        process=SimpleNamespace(pid=999999,info=dict(name=name,cmdline=cmd))
        monkeypatch.setattr(psutil,'process_iter',lambda fields:[process])
        with pytest.raises(RuntimeError):runtime.competing_workers()


def test_retained_archive_through_authenticated_routes_without_new_inference(env,monkeypatch):
    """Explicit optional private archive; no photos or owner evidence in Git.

    This exercises import/overlays only. No wearer confirmation or fashion
    accuracy judgment is fabricated for these historical public photographs.
    """
    import cv2
    import numpy as np
    archive=os.getenv('SMART_WARDROBE_E17_RETAINED_ARCHIVE')
    if not archive:pytest.skip('Explicit private retained-archive path not supplied')
    archive=Path(archive)
    records=[json.loads(line) for line in (archive/'YOLO_RESULTS.jsonl').read_text().splitlines()]
    images=json.loads((archive/'FROZEN_EXPECTATIONS.json').read_text())['images']
    client,_,_=env;garments=0
    monkeypatch.setattr(flow,'available',lambda:True)
    for record in records:
        original=(archive/'photos'/f'{record["id"]}.jpg').read_bytes()
        assert sha256(original).hexdigest()==images[record['id']]['sha256']
        pixels=cv2.imdecode(np.frombuffer(original,np.uint8),cv2.IMREAD_COLOR)
        ok,encoded=cv2.imencode('.png',pixels);assert ok
        photo=client.post('/api/v1/outfit-review-pilot/photos',files={'file':('retained.png',encoded.tobytes(),'image/png')},data={'permission':'true'}).json()['id']
        def retained(png,binding,progress):
            output=deepcopy(record['output']);media=[]
            for row in output['results']:
                files={kind:Path(row[kind+'_path']).read_bytes() for kind in ('mask_png','crop_png')}
                assert all(sha256(v).hexdigest()==row[k+'_sha256'] for k,v in files.items())
                media.append(files)
            return dict(capture=dict(binding=binding,output=output,provenance=dict(device='cpu',
                historical_source=record['id'],model_execution=False,source_image_sha256=sha256(original).hexdigest())),
                media=media,metrics=dict(fixture_replay=True,model_execution=False))
        monkeypatch.setattr(flow,'extractor',lambda:retained)
        response=client.post(f'/api/v1/outfit-review-pilot/photos/{photo}/extract',json=permission())
        assert response.status_code==200,response.text
        value=response.json();assert value['state']=='review_needed'
        assert len(value['proposals']['garments'])==record['output']['num_garments']
        assert value['proposals']['confirmed'] is False and value['proposals']['usable'] is False
        for garment in value['proposals']['garments']:
            response=client.get(f'/api/v1/outfit-review-pilot/photos/{photo}/extraction/{"e"*32}/items/{garment["id"]}/overlay')
            assert response.status_code==200 and response.content.startswith(b'\x89PNG')
        garments+=len(value['proposals']['garments'])
    assert len(records)==6 and garments==9
