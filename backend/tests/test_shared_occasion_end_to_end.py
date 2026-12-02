"""Consumer HTTP/UI verification; research data are disposable and explicit."""
from pathlib import Path
from io import BytesIO
import copy,json,os,time
import pytest
from PIL import Image
from tests.test_shared_occasion_policy import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,sports_control)
from app.application.recommendation import registered_recommendations as dispatch

DEMOS=[
 dict(id='T01',assistant="I'm attending a job interview.",review='Is this outfit suitable for a job interview?',context='professional.job_interview',style='smart casual'),
 dict(id='T02',assistant="I'm attending an employment screening and I need black trousers.",review='Could this outfit work for an employment screening? I need black trousers.',context='professional.job_interview',style='smart casual'),
 dict(id='T03',assistant='I have a presentation tomorrow.',review='Is this outfit suitable for a presentation?',context='academic.presentation',style='smart casual'),
 dict(id='T04',assistant="I'm attending a wedding.",review='Is this outfit suitable for a wedding?',context='ceremony.wedding',style='smart casual'),
 dict(id='T05',assistant="I'm joining a nuptial ceremony.",review='Would this outfit work for a nuptial ceremony?',context='ceremony.wedding',style='smart casual'),
 dict(id='T06',assistant="I'm heading out for some retail therapy.",review='Is this outfit suitable for some retail therapy?',context='everyday.shopping',style='casual'),
 dict(id='T07',assistant="I'm going somewhere to lift weights and do cardio.",review='Is this outfit suitable for lifting weights and doing cardio?',context='activity.sports_exercise',style='sporty'),
 dict(id='T08',assistant="I'm playing badminton and I need black shorts.",review="I'm playing badminton. I need black shorts.",context='activity.sports_exercise',style='sporty'),
 dict(id='T09',assistant="I'm going for a picnic.",review='Is this outfit suitable for a picnic?',context='leisure.outdoor_recreation',style='casual'),
 dict(id='T10',assistant="I'm attending a music festival.",review='Is this outfit suitable for a music festival?',context='social.festival_carnival',style='streetwear'),
 dict(id='T11',assistant="I'm going to a party.",review='Is this outfit suitable for a party?',context='social.general_party',style='smart casual'),
]

def configure_review(monkeypatch,tmp_path):
    from app.api import outfit_review_active_routes as routes
    from app.application.outfit_review.temporary_store import TemporaryStore
    from app.development.outfit_review_pilot.store import LocalPilot
    from app.application.outfit_review import review_dispatch
    root=tmp_path/'shared-review-private';store=TemporaryStore(root,LocalPilot(tmp_path/'legacy-private'),cleanup=False)
    monkeypatch.setattr(routes,'instance',lambda:store)
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_ENABLED','true');monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SHARED)
    return store

def image():
    out=BytesIO();Image.new('RGB',(128,192),(59,82,117)).save(out,format='PNG');return out.getvalue()

def review_body(raw,style):
    from tests.test_outfit_review_partial_appearance import data
    body=data();body.update(goal=raw,occasion='',requirements='',review_request_version='outfit-review-request-1.2.9',palette_goal='not_requested',style_goal='not_requested')
    fact=lambda value:dict(state='observed',values=[value])
    for g in body['garments']:g['style']=fact(style.replace(' ','_'));g['pattern']=fact('plain')
    body['garments'][0].update(category='shirt',colours=fact('white'))
    body['garments'][1].update(category='trousers',colours=fact('black'))
    if 'shorts' in raw:
        body['garments'][0]['category']='jersey';body['garments'][1]['category']='shorts'
    body['occasion_review']=dict(goal_text=raw,occasion_text='',requirements_text='',intended_style=None,requirements_state='none_known',dress_code=None,confirmed=True)
    return body

@pytest.mark.skipif(os.getenv('SMART_WARDROBE_SHARED_ACTUAL_CPU')!='true',reason='Explicit guarded genuine CPU NLP/API run required')
def test_genuine_cpu_models_normal_assistant_and_reviewer(mixed,monkeypatch,tmp_path,request):
    import psutil,msvcrt,threading,hashlib
    from app.development.mixed_wardrobe import semantic_model as models,semantic_shared
    from app.application.outfit_review import review_dispatch
    client,_,wearer,ids,_,_=mixed;out=Path(os.environ['SMART_WARDROBE_SHARED_EVIDENCE']);out.mkdir(parents=True,exist_ok=True)
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,'shared_occasion_v1')
    import httpx
    client.base_url=httpx.URL('http://localhost')
    sports_control(client,ids);store=configure_review(monkeypatch,tmp_path)
    # Verify transport and confirmation setup before any model loading.
    ready=client.get('/api/v1/outfit-reviews/clothes/capabilities');assert ready.status_code==200,ready.text
    assert psutil.virtual_memory().available>=8*2**30,'Unchanged 8 GiB preload admission failed; no model loaded'
    lease=(out.parent/'recommender_cpu_validation.lock').open('a+b');lease.seek(0)
    if not lease.read(1):lease.write(b'0');lease.flush()
    lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_NBLCK,1)
    def release():
        if not lease.closed:lease.seek(0);msvcrt.locking(lease.fileno(),msvcrt.LK_UNLCK,1);lease.close()
    request.addfinalizer(release)
    samples=[];stop=threading.Event();me=psutil.Process()
    def monitor():
        while not stop.wait(.2):samples.append(dict(time=time.time(),available_ram_gib=psutil.virtual_memory().available/2**30,rss_gib=me.memory_info().rss/2**30,cpu_percent=me.cpu_percent()))
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    def finish():
        stop.set();thread.join(2);(out/'RESOURCES.json').write_text(json.dumps({'samples':samples,'runtime_floor_gib':2,'unsafe':[s for s in samples if s['available_ram_gib']<2]},indent=2))
    request.addfinalizer(finish)
    identity=semantic_shared.model_identity();(out/'FROZEN.json').write_text(json.dumps(dict(identity=identity,demos=DEMOS,source_image='Authored plain development PNG, no recognition or human validation',live_database_modified=False),indent=2))
    start=time.perf_counter();dispatch.active()._guarded_cpu(lambda:None);load_seconds=time.perf_counter()-start
    assert next(models.load()[2].parameters()).device.type=='cpu'
    # Each normal authenticated HTTP call executes current real interpretation.
    records=[];base='/api/v1/outfit-reviews/clothes'
    for case in DEMOS:
        started=time.perf_counter();a=post(client,wearer,case['assistant']);ab=a.json()
        (out/(case['id']+'_ASSISTANT.json')).write_text(json.dumps(dict(raw=case['assistant'],http=a.status_code,body=ab,seconds=time.perf_counter()-started),indent=2))
        assert a.status_code==201,a.text
        assert ab['provenance']['registered_wardrobe_selection']['semantic_proposal']['slots']['context']==case['context']
        assert ab['score_metadata']['weights']==[{'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
        photo=client.post(base+'/photos',files={'file':('development-control.png',image(),'image/png')},data={'permission':'true'})
        assert photo.status_code==201,photo.text
        body=review_body(case['review'],case['style']);started=time.perf_counter();r=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body);rb=r.json()
        (out/(case['id']+'_REVIEW.json')).write_text(json.dumps(dict(raw=case['review'],http=r.status_code,body=rb,seconds=time.perf_counter()-started),indent=2))
        assert r.status_code==200,r.text
        result=rb['occasion_feedback'];assessment=result['review_assessment'];assert result['version']=='active-review-request-feedback-1.4.9'
        assert {e['interpretation']['context'] for e in assessment['request']['occasions']}=={case['context']}
        assert not assessment['request']['unresolved'],assessment['request']['unresolved']
        assert assessment['appearance_evaluation']['scores'] is None
        if case['id']=='T04':assert assessment['request']['occasions'][0]['interpretation']['role_assumption']=='guest'
        if case['id'] in ('T02','T08'):assert assessment['requirements'] and all(r['truth'] is True for r in assessment['requirements'])
        record=dict(id=case['id'],assistant=ab,review=rb);records.append(record)
    assert semantic_shared.model_identity()==identity
    assert not any(s['available_ram_gib']<2 for s in samples)
    (out/'SUMMARY.json').write_text(json.dumps(dict(genuine_cpu_models=True,model_load_seconds=load_seconds,paired_results=len(records),real_photo=False,live_wardrobe_modified=False,student1_extraction_executed=False),indent=2))


def test_normal_review_transport_confirmation_and_saved_result_without_models(mixed,monkeypatch,tmp_path):
    import httpx
    from tests.test_shared_occasion_policy import install
    client,_,wearer,ids,_,_=mixed;client.base_url=httpx.URL('http://localhost');install(monkeypatch);configure_review(monkeypatch,tmp_path)
    base='/api/v1/outfit-reviews/clothes'
    photo=client.post(base+'/photos',files={'file':('controlled.png',image(),'image/png')},data={'permission':'true'})
    assert photo.status_code==201,photo.text
    body=review_body('Is this outfit suitable for a wedding?','smart casual')
    r=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body)
    assert r.status_code==200,r.text
    value=r.json()['occasion_feedback'];assert value['version']=='active-review-request-feedback-1.4.9'
    assert not value['review_assessment']['request']['unresolved']
    assert value['review_assessment']['request']['occasions'][0]['interpretation']['role_assumption']=='guest'
    # Identical completed review is recovered; no language work or extraction.
    from app.development.mixed_wardrobe import semantic_model
    monkeypatch.setattr(semantic_model,'load',lambda:pytest.fail('Saved feedback attempted a new model load'))
    recovered=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body).json()
    assert recovered['occasion_feedback']==r.json()['occasion_feedback']
    assert recovered['expires_in_seconds']<=r.json()['expires_in_seconds']  # polling never renews the original lease


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_SHARED_BROWSER')!='true',reason='Explicit disposable real-browser opt-in')
def test_both_consumer_interfaces_use_shared_occasions(mixed,monkeypatch,tmp_path):
    from tests.test_shared_occasion_policy import install
    from tests.test_active_minilm_registered import run_registered_browser
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids);configure_review(monkeypatch,tmp_path)
    out=Path(os.environ['SMART_WARDROBE_SHARED_BROWSER_EVIDENCE']);out.mkdir(parents=True,exist_ok=True);(out/'CONTROL.png').write_bytes(image())
    run_registered_browser(client,wearer,module,out,'shared_occasion_v1',browser_config='playwright.shared-occasion.config.ts')
    (out/'METHOD.json').write_text(json.dumps(dict(browser='Actual Chrome / Next / authenticated disposable API',language='Retained genuine dependency and MiniLM evidence; no new inference',live_wardrobe_modified=False,recognition_executed=False)))
