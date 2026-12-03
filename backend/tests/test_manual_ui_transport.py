"""Normal consumer HTTP routes, retained genuine NLP and disposable facts."""
import httpx,os,json
from pathlib import Path
import pytest
from tests.test_shared_occasion_end_to_end import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post,sports_control,configure_review,image,review_body)
from tests.test_manual_ui_corrections import install


def test_manual_corrections_reach_consumer_api_without_models(mixed,monkeypatch,tmp_path):
    from app.application.outfit_review import review_dispatch
    client,_,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids)
    client.base_url=httpx.URL('http://localhost');configure_review(monkeypatch,tmp_path)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.MANUAL)
    for raw in ['I have a presentation tomorrow.',"I'm attending a wedding.","I'm joining a nuptial ceremony."]:
        r=post(client,wearer,raw);assert r.status_code==201,r.text
        assessment=r.json()['registered_wardrobe_display']['decision']['evidence_assessment']
        assert assessment['version']=='recommendation-evidence-assessment-1.0.1'
        assert assessment['kind']=='recorded_target_match'
        if 'wedding' in raw or 'nuptial' in raw:assert 'guest attendance is assumed' in assessment['assumptions'][0]
    base='/api/v1/outfit-reviews/clothes'
    photo=client.post(base+'/photos',files={'file':('control.png',image(),'image/png')},data={'permission':'true'})
    assert photo.status_code==201,photo.text
    body=review_body('Does this outfit contain a black shirt suitable for shopping?','casual')
    body['review_request_version']=review_dispatch.MANUAL
    body['garments'][0]['category']='top';body['garments'][0]['colours']=dict(state='observed',values=['black'])
    r=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body)
    assert r.status_code==200,r.text
    assessment=r.json()['occasion_feedback']['review_assessment']
    assert not assessment['request']['unresolved']
    assert assessment['requirements'][0]['assessment_purpose']=='inventory_question'
    assert assessment['requirements'][0]['truth'] is None
    value=assessment['appearance_evaluation']
    assert 'generic Top category' in value['overall']
    assert 'This does not meet your requirement' not in str(value)
    assert any(d['dimension']=='inventory' for d in value['dimensions'])


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_MANUAL_BROWSER')!='true',reason='Explicit disposable actual-browser verification')
def test_manual_corrections_actual_browser(mixed,monkeypatch,tmp_path):
    from app.application.outfit_review import review_dispatch
    from app.infrastructure.persistence import history_retention as policy
    from tests.test_history_retention_integration import seed
    from tests.test_active_minilm_registered import run_registered_browser
    client,legacy,wearer,ids,_,_=mixed;module=install(monkeypatch);sports_control(client,ids)
    configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.MANUAL)
    monkeypatch.setenv(policy.ENV,policy.PROFILE)
    with module.RegisteredStore().connection() as c:seed(c,legacy.catalog['owner_id'],wearer,list(ids.values()),99)
    out=Path(os.environ['SMART_WARDROBE_MANUAL_BROWSER_EVIDENCE']);out.mkdir(parents=True,exist_ok=True)
    (out/'CONTROL.png').write_bytes(image())
    run_registered_browser(client,wearer,module,out,'manual_corrections_v1',browser_config='playwright.manual-corrections.config.ts')
    (out/'METHOD.json').write_text(json.dumps(dict(browser='Actual Chrome/Next and authenticated disposable backend',nlp='Retained genuine traces',models_executed=False,live_data_changed=False)))


def test_complete_targeted_corrected_retained_api_replay(mixed,monkeypatch,tmp_path):
    """Same 39 expectations, no second genuine batch or altered source facts."""
    from app.application.outfit_review import review_dispatch
    client,_,wearer,ids,_,_=mixed;install(monkeypatch);sports_control(client,ids)
    client.base_url=httpx.URL('http://localhost');configure_review(monkeypatch,tmp_path)
    monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.MANUAL)
    data=json.loads(Path(__file__).with_name('fixtures').joinpath('manual_ui_requests.json').read_text())
    results=[];failures=[]
    for index,(raw,wanted,context) in enumerate(data['assistant'],1):
        r=post(client,wearer,raw);b=r.json();p=b.get('provenance',{}).get('registered_wardrobe_selection',{}).get('semantic_proposal',{})
        ok=r.status_code==201 and p.get('slots',{}).get('context')==context if wanted=='Selected' else r.status_code==422 and (wanted=='refused' or wanted in json.dumps(b))
        results.append(dict(id='A'+str(index).zfill(2),passed=ok,http=r.status_code,body=b))
        if not ok:failures.append((raw,r.status_code,b.get('context_reason',b.get('status'))))
    base='/api/v1/outfit-reviews/clothes'
    for index,(raw,category,context,wanted) in enumerate(data['reviewer'],1):
        photo=client.post(base+'/photos',files={'file':('control.png',image(),'image/png')},data={'permission':'true'})
        assert photo.status_code==201,photo.text
        body=review_body(raw,'sporty' if category=='jersey' else 'casual');body['review_request_version']=review_dispatch.MANUAL
        body['garments'][0].update(category=category,colours=dict(state='observed',values=['black']))
        r=client.post(base+'/photos/'+photo.json()['id']+'/evaluate',json=body);b=r.json();a=b.get('occasion_feedback',{}).get('review_assessment',{});req=a.get('request',{})
        contexts={e['interpretation']['context'] for e in req.get('occasions',[])};questions=[x for x in a.get('requirements',[]) if x.get('assessment_purpose')=='inventory_question']
        ok=r.status_code==200 and not req.get('unresolved') and contexts==({context} if context else set())
        if type(wanted) is bool:ok=ok and bool(questions) and all(x['truth'] is wanted for x in questions)
        elif wanted=='unresolved':ok=ok and bool(questions) and all(x['truth'] is None for x in questions)
        elif wanted=='mandatory_conflict':ok=ok and not questions and any(x['truth'] is False and not x['optional'] for x in a.get('requirements',[]))
        elif wanted=='not_inventory':ok=ok and not questions
        results.append(dict(id='R'+str(index).zfill(2),passed=bool(ok),http=r.status_code,body=b))
        if not ok:failures.append((raw,r.status_code,req.get('unresolved'),[(x.get('assessment_purpose'),x['truth']) for x in a.get('requirements',[])]))
    out=Path(os.getenv('SMART_WARDROBE_MANUAL_REPLAY_EVIDENCE',str(tmp_path/'replay-results')));out.mkdir(parents=True,exist_ok=True)
    (out/'CORRECTED_REPLAY.json').write_text(json.dumps(dict(method='Corrected replay, not fresh NLP accuracy',total=len(results),passed=sum(x['passed'] for x in results),failures=failures,results=results),indent=2),encoding='utf8')
    assert not failures,failures
