"""Disposable authenticated E14B HTTP checks; no live data or inference."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json

from fastapi.testclient import TestClient
from PIL import Image, PngImagePlugin
import pytest

from app.development.outfit_review_pilot import occasion_view as view
from app.infrastructure import security
from tests.test_outfit_review_local_pilot import env, upload, body, evaluate
from tests.test_outfit_review_occasion_preview import package


@pytest.fixture
def demo(env, package, monkeypatch):
    manifest = json.loads((package/'CASE_MANIFEST.json').read_text())
    manifest['scenarios'][0]['id']='A';manifest['scenarios'][1]['id']='B'
    raw=json.dumps(manifest).encode();(package/'CASE_MANIFEST.json').write_bytes(raw)
    monkeypatch.setattr(view,'DEMO_FOLDER',package)
    monkeypatch.setattr(view,'DEMO_MANIFEST_SHA',sha256(raw).hexdigest())
    monkeypatch.setattr(view,'DEMO_IMAGE_SHA',manifest['image']['sha256'])
    from app.application.outfit_review.images import prepare_image
    identity,_=prepare_image((package/'image.png').read_bytes())
    monkeypatch.setattr(view,'DEMO_PIXELS_SHA',identity.oriented_pixels_sha256)
    return env


def real_body(code=None):
    data=body();data.update(occasion='A local social meeting',requirements=code or '')
    for g in data['garments']:g['style']=dict(state='observed',values=['casual'])
    data['occasion_review']=dict(goal_text=data['goal'],occasion_text=data['occasion'],requirements_text=data['requirements'],
        intended_style='casual',requirements_state='code_only' if code else 'none_known',dress_code='smart_casual' if code else None,confirmed=True)
    return data


def test_demo_uses_same_verified_inventory_and_writes_no_pilot_records(demo):
    client,store,_=demo
    catalog=client.get('/api/v1/outfit-review-pilot/occasion-demo')
    assert catalog.status_code==200 and catalog.json()['synthetic'] is True
    assert catalog.json()['label']=='Synthetic development example — not a real wearer submission.'
    before=list(store.root.rglob('*'))
    rows=[client.post('/api/v1/outfit-review-pilot/occasion-demo/evaluate',json={'scenario_id':id}).json() for id in ('A','B','A')]
    assert rows[0]==rows[2]
    assert rows[0]['assessment']['inventory']==rows[1]['assessment']['inventory']
    assert 'plausible' in rows[0]['presentation']['summary'] and 'mismatch' in rows[1]['presentation']['summary']
    assert rows[1]['assessment']['suggestions'][0]['owned_alternative'] is False
    assert list(store.root.rglob('*'))==before
    assert client.get('/api/v1/outfit-review-pilot/occasion-demo/image').status_code==200
    assert not (store.path('UNIT_ACCOUNT','formal')).exists()


def test_demo_obeys_auth_dev_gate_proxy_and_rejects_client_fixture_replacement(demo,monkeypatch):
    client,_,app=demo;url='/api/v1/outfit-review-pilot/occasion-demo'
    assert client.get(url,headers={'Authorization':'Bearer bad'}).status_code==401
    with TestClient(app,base_url='http://localhost',client=('127.0.0.1',1)) as anonymous:
        assert anonymous.get(url,headers={'X-User-Id':'UNIT_ACCOUNT'}).status_code==401
    assert client.get(url,headers={'Origin':'https://evil.example'}).status_code==403
    assert client.post(url+'/evaluate',json={'scenario_id':'B','garments':[]}).status_code==422
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED','false')
    assert client.get(url).status_code==503
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','production')
    assert client.get(url).status_code==404


def test_demo_asset_tampering_refuses_but_real_upload_is_independent(demo):
    client,_,_=demo
    (view.DEMO_FOLDER/'image.png').write_bytes(b'changed')
    assert client.get('/api/v1/outfit-review-pilot/occasion-demo/image').status_code==422
    assert upload(client)  # No dependency on demo availability for a genuine path.


def test_known_demo_cannot_be_uploaded_or_reencoded_as_real(demo):
    client,store,_=demo;payload=(view.DEMO_FOLDER/'image.png').read_bytes()
    for data in (payload,):
        assert client.post('/api/v1/outfit-review-pilot/photos',files={'file':('demo.png',data,'image/png')},data={'permission':'true'}).status_code==422
    with Image.open(BytesIO(payload)) as im:
        info=PngImagePlugin.PngInfo();info.add_text('test','reencoded synthetic fixture')
        buf=BytesIO();im.save(buf,format='PNG',pnginfo=info)
    assert sha256(buf.getvalue()).hexdigest()!=view.DEMO_IMAGE_SHA
    assert client.post('/api/v1/outfit-review-pilot/photos',files={'file':('again.png',buf.getvalue(),'image/png')},data={'permission':'true'}).status_code==422
    assert not list(store.root.rglob('*'))


def test_real_opt_in_preserves_e6_and_revalidates_current_source(env):
    client,store,_=env;id=upload(client);data=real_body()
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    result=response.json();new=result['occasion_feedback']
    assert new['assessment']['synthetic'] is False and new['presentation']['synthetic'] is False
    assert new['assessment']['source_binding']['inventory_record_sha256']==result['candidate']['source_sha256']
    assert result==evaluate(client,id,data).json()
    assert new['assessment']['e6']==result['feedback']
    assert new['assessment']['typed_occasion']['dress_code'] is None
    altered=deepcopy(data);altered['occasion']='A different event'
    assert evaluate(client,id,altered).status_code==422
    assert len(list(store.path('UNIT_ACCOUNT','requests',id).iterdir()))==1


@pytest.mark.parametrize('requirements',['not Smart casual','Smart casual or formal','Smart casual; cotton required','Invitation says smart casual'])
def test_free_text_is_not_silently_made_a_verified_code(env,requirements):
    client,store,_=env;id=upload(client);data=real_body(requirements)
    assert evaluate(client,id,data).status_code==422
    assert not store.path('UNIT_ACCOUNT','requests',id).exists()


def test_explicit_code_unresolved_requirements_and_scoped_suggestion(env):
    client,_,_=env;id=upload(client);data=real_body('Smart casual')
    # Multiple recorded styles without the target are unresolved for this member,
    # so advice must select the second member's independently known mismatch.
    data['garments'][0]['style']['values']=['casual','classic']
    result=evaluate(client,id,data);assert result.status_code==200,result.text
    new=result.json()['occasion_feedback']['assessment']
    assert new['appearance_comparison']['truth'] is False
    assert 'You stated an appearance requirement' in new['text'] and 'The invitation asks' not in new['text']
    assert new['suggestions'][0]['garment_id']=='lower2'
    assert new['suggestions'][0]['source_evidence']==['item2.style']
    assert new['suggestions'][0]['owned_alternative'] is False
    unresolved=real_body('Smart casual or formal; weather protection unknown')
    unresolved['occasion_review'].update(requirements_state='unresolved',dress_code=None)
    result=evaluate(client,id,unresolved);assert result.status_code==200,result.text
    new=result.json()['occasion_feedback']['assessment']
    assert new['styling_assessment']=='unresolved_stated_requirements' and new['suggestions']==[]
    assert new['typed_occasion']['dress_code'] is None


def test_real_confirmation_and_formal_contract_cannot_be_bypassed(env):
    client,store,_=env;id=upload(client)
    for flag in ('manual_confirmed','goal_confirmed','real_photo_confirmed'):
        data=real_body();data[flag]=False
        assert evaluate(client,id,data).status_code==422
    formal=real_body();formal.update(mode='formal',not_previously_exposed=True)
    assert evaluate(client,id,formal).status_code==422
    formal['occasion_review']=None
    assert evaluate(client,id,formal).status_code==422
    assert not store.path('UNIT_ACCOUNT','requests',id).exists() and not store.path('UNIT_ACCOUNT','formal').exists()


def test_no_soft_opt_in_keeps_original_request_receipt_and_source_requirements(env):
    client,store,_=env;id=upload(client);data=body()
    first=evaluate(client,id,data);assert first.status_code==200,first.text
    data['occasion_review']=None
    assert first.json()==evaluate(client,id,data).json()
    assert 'occasion_feedback' not in first.json()
    assert len(list(store.path('UNIT_ACCOUNT','requests',id).iterdir()))==1
