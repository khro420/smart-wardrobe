import io
import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from PIL import Image
from app.api import outfit_review_active_routes as routes
from app.application.outfit_review.temporary_store import TemporaryStore
from app.development.outfit_review_pilot.store import LocalPilot
from app.application.outfit_review import review_dispatch

BASE='/outfit-reviews/clothes'
@pytest.fixture
def api(tmp_path):
    now=[1000.0]; shared=LocalPilot(tmp_path/'shared')
    store=TemporaryStore(tmp_path/'active',shared,clock=lambda:now[0],cleanup=False)
    app=FastAPI();app.include_router(routes.router)
    app.dependency_overrides[routes.owner]=lambda x_owner=Header(default='alice'):x_owner
    app.dependency_overrides[routes.service]=lambda:store
    with TestClient(app,base_url='http://localhost',client=('127.0.0.1',5000)) as client:yield client,store,now
    store.close()

def body(goal=''):
    fact=lambda value:dict(state='observed',values=[value])
    return dict(mode='quick',goal=goal,occasion='',requirements='',palette_goal='not_requested',style_goal='not_requested',
        garments=[dict(id='g1',category='shirt',role='upper',colours=fact('white'),pattern=fact('plain'),style=fact('classic'))],
        layers=[],manual_confirmed=True,goal_confirmed=True,real_photo_confirmed=False,
        review_request_version=review_dispatch.selected(),occasion_review=dict(goal_text=goal,occasion_text='',requirements_text='',intended_style=None,requirements_state='none_known',dress_code=None,confirmed=True))

def manual(client):
    r=client.post(BASE+'/sessions/manual',json={});assert r.status_code==201,r.text
    return r.json()['id']

def photo(client):
    image=io.BytesIO();Image.new('RGB',(128,128),'white').save(image,format='PNG')
    r=client.post(BASE+'/photos',files={'file':('outfit.png',image.getvalue(),'image/png')},data={'permission':'true'})
    assert r.status_code==201,r.text
    return r.json()['id']

def test_manual_general(api,monkeypatch):
    client,_,_=api;session=manual(client)
    def unexpected(*args):raise AssertionError('Empty requests must not be interpreted')
    monkeypatch.setattr(review_dispatch,'resolve',lambda v:(unexpected,'test'))
    r=client.post(f'{BASE}/photos/{session}/evaluate',json=body())
    assert r.status_code==200,r.text
    assert r.json()['source_kind']=='manual' and 'occasion_feedback' not in r.json()
    assert r.json()['candidate']['confirmed_facts']['item1.category']['value']==['shirt']
    assert not api[1].path('alice','photos',session,'image.png').exists()

def test_manual_and_photo_questions_use_same_evaluator(api,monkeypatch):
    client,_,_=api; calls=[]
    def builder(record,candidate,feedback,data,source):
        calls.append((record['data']['source']['kind'],data['goal']))
        return {'test_marker':'shared evaluator'}
    monkeypatch.setattr(review_dispatch,'resolve',lambda v:(builder,'test'))
    for session,is_photo in [(manual(client),False),(photo(client),True)]:
        payload=body('Does my outfit work?');payload['real_photo_confirmed']=is_photo
        r=client.post(f'{BASE}/photos/{session}/evaluate',json=payload)
        assert r.status_code==200,r.text
        assert r.json()['occasion_feedback']['test_marker']=='shared evaluator'
    assert [v[0] for v in calls]==['manual_garment_declaration','real_photo']

def test_photo_general(api):
    client,_,_=api; session=photo(client);payload=body();payload['real_photo_confirmed']=True
    r=client.post(f'{BASE}/photos/{session}/evaluate',json=payload)
    assert r.status_code==200,r.text
    assert r.json()['source_kind']=='photo' and 'occasion_feedback' not in r.json()

@pytest.mark.parametrize('field,value',[('manual_confirmed',False),('garments',[])])
def test_unconfirmed_and_empty_rejected(api,field,value):
    client,_,_=api;session=manual(client);payload=body();payload[field]=value
    r=client.post(f'{BASE}/photos/{session}/evaluate',json=payload)
    assert r.status_code==422,r.text

def test_session_ownership_expiry_and_source_integrity(api):
    client,store,now=api;session=manual(client)
    assert client.post(f'{BASE}/photos/{session}/evaluate',json=body(),headers={'x-owner':'bob'}).status_code==404
    assert client.post(f'{BASE}/photos/{"f"*32}/evaluate',json=body()).status_code==404
    assert client.get(f'{BASE}/photos/{session}').status_code==404
    now[0]+=901
    assert client.post(f'{BASE}/photos/{session}/evaluate',json=body()).status_code in (404,410)



@pytest.mark.parametrize("is_photo",[False,True])
def test_mandatory_requirement_uses_existing_evaluator(api,monkeypatch,is_photo):
    from app.application.outfit_review import review_request_v128,partial_appearance
    client,_,_=api;session=photo(client) if is_photo else manual(client)
    payload=body('My outfit must be formal.');payload['real_photo_confirmed']=is_photo
    payload['garments'][0]['style']={'state':'observed','values':['sporty']}
    source=dict(field='goal',start=0,end=len(payload['goal']),text=payload['goal'])
    group=dict(role='all_selected',quantifier='all_present',conditions=[dict(attribute='style',operator='contains_any',values=['formal'])])
    clause=dict(source=source,document=dict(request={},grammar_version='CPU_COMPILED_CONTROL',revision='c'*64,hard_intent=dict(conditions=dict(groups=[group])),optional=None))
    interpreted=dict(version='test',sources=dict(goal=payload['goal'],occasion='',requirements=''),intents=[],clauses=[clause],occasions=[],unresolved=[],fully_interpreted=True,identity_sha256='b'*64)
    monkeypatch.setattr(review_request_v128,'interpret',lambda *args:interpreted)
    monkeypatch.setattr(review_request_v128,'validate',lambda *args:None)
    monkeypatch.setattr(partial_appearance,'goal_requirements',lambda raw:dict(state='interpreted',has_conditions=True,requirements={'style':['formal']}))
    r=client.post(f'{BASE}/photos/{session}/evaluate',json=payload)
    assert r.status_code==200,r.text
    feedback=r.json()['occasion_feedback']
    assert feedback['review_assessment']['requirements'][0]['disposition']=='supported_conflict'
    if is_photo:
        assert feedback['assessment']['image_sha256']
    else:
        assert feedback['assessment']['image_sha256'] is None
        assert 'manual_declaration_sha256' in feedback['assessment']['source_binding']

def test_manual_source_tampering_and_photo_source_reference_rejected(api):
    client,store,_=api; session=manual(client)
    payload=body();payload['student1_source']={'request_id':'a'*32,'capture_sha256':'b'*64,'reviewed':True,'garment_reviews':[]}
    assert client.post(f'{BASE}/photos/{session}/evaluate',json=payload).status_code==422
    store.path('alice','photos',session,'source.json').write_text('{}')
    assert client.post(f'{BASE}/photos/{session}/evaluate',json=body()).status_code==409


def test_photo_confirmation_still_required(api):
    client,_,_=api;session=photo(client)
    assert client.post(f'{BASE}/photos/{session}/evaluate',json=body()).status_code==422


@pytest.mark.parametrize('goal',['','Does my outfit work?'])
def test_photo_extraction_review_remains_required_and_bound(api,monkeypatch,goal):
    from app.development.outfit_review_pilot import student1_analysis
    client,_,_=api;session=photo(client);payload=body(goal);payload['real_photo_confirmed']=True
    payload['garments'][0]['id']='student1-1'
    payload['student1_source']=dict(request_id='a'*32,capture_sha256='b'*64,reviewed=True,garment_reviews=[dict(id='student1-1',decision='keep')])
    view=dict(state='review_needed',capture_sha256='b'*64,binding=dict(photo_id=session),proposals=dict(garments=[dict(id='student1-1')],supporting=[dict(source_item_id='student1-1',mask_sha256='c'*64)]))
    monkeypatch.setattr(student1_analysis,'status',lambda *args:view)
    if goal:monkeypatch.setattr(review_dispatch,'resolve',lambda v:(lambda *args:{'test_marker':'shared evaluator'},'test'))
    r=client.post(f'{BASE}/photos/{session}/evaluate',json=payload)
    assert r.status_code==200,r.text
    assert r.json()['analysis_provenance']['source']=='Student 1 extraction'
    payload['student1_source']['reviewed']=False
    assert client.post(f'{BASE}/photos/{session}/evaluate',json=payload).status_code==422
