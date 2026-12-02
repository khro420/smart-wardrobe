"""CPU-only HTTP doubles: no real photos, reviewers, DB writes or model calls."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.api import outfit_review_pilot_routes as routes
from app.development.outfit_review_pilot.store import LocalPilot,engine
from app.infrastructure import security


@pytest.fixture
def env(tmp_path,monkeypatch):
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','development')
    monkeypatch.setenv('SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED','true')
    store=LocalPilot(tmp_path/'private')
    monkeypatch.setattr(routes,'instance',lambda:store)
    # Check genuine signature/expiry handling, with only revocation DB I/O doubled.
    monkeypatch.setattr(security.revocations,'is_revoked',lambda *args:False)
    def forbidden(*args,**kwargs):raise AssertionError('No subprocess or model execution is permitted')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
    client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',55001))
    client.headers['Authorization']='Bearer '+security.issue_access_token('UNIT_ACCOUNT')
    return client,store,app


def png(colour='purple'):
    buf=BytesIO();Image.new('RGB',(128,192),colour).save(buf,format='PNG');return buf.getvalue()


def upload(client,colour='purple'):
    response=client.post('/api/v1/outfit-review-pilot/photos',files={'file':('unit.png',png(colour),'image/png')},data={'permission':'true'})
    assert response.status_code==201,response.text
    return response.json()['id']


def body(mode='quick'):
    fact=lambda value:dict(state='observed',values=[value])
    return dict(mode=mode,case_id='REAL-DEV-01',goal='Unit fixture: I want shared saved styles and colour coordination.',
        occasion='Unit library example',requirements='Unit requirement: never a compiled venue policy',palette_goal='coordination',style_goal='continuity',
        garments=[dict(id='shirt1',category='shirt',role='upper',colours=fact('white'),pattern=fact('plain'),style=fact('classic')),
            dict(id='lower2',category='trousers',role='lower',colours=dict(state='uncertain',values=['blue','grey']),pattern=fact('plain'),style=fact('classic'))],
        layers=[],manual_confirmed=True,goal_confirmed=True,real_photo_confirmed=True,not_previously_exposed=mode=='formal')


def evaluate(client,id,data):return client.post(f'/api/v1/outfit-review-pilot/photos/{id}/evaluate',json=data)


def add_reviewers(client):
    for n in (1,2):
        response=client.post('/api/v1/outfit-review-pilot/formal/reviewers',json=dict(reviewer_id=f'R{n}',person_ref=f'UNIT_PERSON{n}',actual_human=True,consent_to_review=True,source_reference='Unit test double; not a real reviewer'))
        assert response.status_code==200,response.text


def submission(phase='A',reviewer='R1'):
    answers=dict(facts=dict(source_binding='correct',visual_facts='unassessable',reason='Unit evidence double'),
        palette=dict(judgment='unresolved',reason='Unit uncertain colours'),style=dict(judgment='supports',reason='Unit saved styles'),
        context=dict(judgment='unresolved',reason='Unit context is unverified'),preference=dict(judgment='mixed',reason='Unit taste separate'),
        change=dict(judgment='no_change_needed',reason='No independently justified change'),missing_evidence='Unit uncertain colours',factual_issues=[])
    if phase=='B':answers=dict(more_useful='tie',support=dict(X='supported',Y='supported'),clarity=dict(X='clear',Y='clear'),
        specificity=dict(X='specific',Y='specific'),repetition=dict(X='concise',Y='concise'),suggestion_assessment='no_change_needed',reason='Unit response double',factual_issues=[])
    return dict(phase=phase,reviewer_id=reviewer,actual_independent_response=True,seen_system_outputs=phase=='B',authorship_statement='Unit submission double, never a genuine submission',answers=answers)


def test_authenticated_default_off_production_remote_and_proxy_protection(env,monkeypatch):
    client,store,app=env;url='/api/v1/outfit-review-pilot/capabilities'
    assert client.get(url).json()['enabled']
    assert client.get(url,headers={'Authorization':'Bearer invalid'}).status_code==401
    with monkeypatch.context() as patch:
        patch.setattr(security.revocations,'is_revoked',lambda *args:True)
        assert client.get(url).status_code==401
    with TestClient(app,base_url='http://localhost',client=('127.0.0.1',50100)) as anonymous:
        assert anonymous.get(url,headers={'X-User-Id':'UNIT_ACCOUNT'}).status_code==401
    for headers in ({'Origin':'https://evil.example'},{'X-Forwarded-For':'8.8.8.8'},{'Forwarded':'for=8.8.8.8'},{'X-Forwarded-Host':'evil.example'},
        {'Origin':'http://['},{'X-Forwarded-Host':'localhost:3000,evil.example'},{'Origin':'http://user@localhost:3000'},
        {'X-Forwarded-For':'::ffff:8.8.8.8'}):
        assert client.get(url,headers=headers).status_code==403
    assert client.get(url,headers={'Origin':'http://localhost:3000','X-Forwarded-For':'::1, 127.0.0.1'}).status_code==200
    assert client.get(url,headers={'X-Forwarded-For':'::ffff:127.0.0.1'}).status_code==200
    with TestClient(app,base_url='http://localhost',client=('192.168.1.20',50100)) as remote:
        assert remote.get(url,headers=client.headers).status_code==404
    monkeypatch.delenv('SMART_WARDROBE_OUTFIT_REVIEW_PILOT_ENABLED')
    assert client.get(url).json()['enabled'] is False
    assert client.get('/api/v1/outfit-review-pilot/formal').status_code==503
    monkeypatch.setenv('SMART_WARDROBE_ENVIRONMENT','production')
    assert client.get(url).status_code==404
    assert not list(store.root.iterdir())


@pytest.mark.parametrize('kind',['permission','mime','corrupt','size','dimensions'])
def test_upload_validation_before_private_writes(env,kind):
    client,store,_=env;payload=png();mime='image/png';permission='true'
    if kind=='permission':permission='false'
    if kind=='mime':mime='image/jpeg'
    if kind=='corrupt':payload=b'\x89PNG\r\n\x1a\nnot an image'
    if kind=='size':payload=b'\x89PNG\r\n\x1a\n'+b'x'*(10*1024*1024)
    if kind=='dimensions':
        b=BytesIO();Image.new('RGB',(20,20)).save(b,format='PNG');payload=b.getvalue()
    response=client.post('/api/v1/outfit-review-pilot/photos',files={'file':('../../untrusted.png',payload,mime)},data={'permission':permission})
    assert response.status_code in (415,422)
    assert not list(store.root.iterdir())


def test_private_media_ownership_integrity_safe_paths_and_no_filename_reuse(env):
    client,store,_=env;id=upload(client)
    response=client.get('/api/v1/outfit-review-pilot/photos/'+id)
    assert response.status_code==200 and response.headers['Cache-Control']=='no-store'
    assert response.content.startswith(b'\x89PNG')
    foreign={'Authorization':'Bearer '+security.issue_access_token('OTHER_UNIT')}
    assert client.get('/api/v1/outfit-review-pilot/photos/'+id,headers=foreign).status_code==404
    assert client.get('/api/v1/outfit-review-pilot/photos/not-an-id').status_code==404
    with pytest.raises(ValueError,match='Unsafe'):store.path('UNIT_ACCOUNT','../foreign')
    store.path('UNIT_ACCOUNT','photos',id,'image.png').write_bytes(png('red'))
    assert client.get('/api/v1/outfit-review-pilot/photos/'+id).status_code==409
    assert evaluate(client,id,body()).status_code==409


def test_manual_preview_preserves_unknowns_goal_evidence_context_and_no_human_credit(env):
    client,store,_=env;id=upload(client);data=body()
    before_runtime={name for name in sys.modules if name.startswith('app.application.outfit_review') and name.endswith('.runtime')}
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    result=response.json();candidate=result['candidate']
    assert result==evaluate(client,id,data).json()
    assert result['human_validation_credit']==0 and not result['production_activation']
    assert 'not historical D2' in result['baseline']['renderer']
    assert candidate['confirmed_facts']['item1.colours']['garment_ids']==['shirt1']
    assert candidate['unconfirmed_details']['item2.colours']['value']==['blue','grey']
    assert 'item2.colours' not in candidate['confirmed_facts'] and candidate['wearer_declared_layers']==[]
    assert candidate['context_status']=='context_unverified' and candidate['known_requirements']==[data['requirements']]
    assert candidate['scores'] is None and candidate['garment_changes']==[]
    assert candidate['interpretations'][1]['goal']['source_text']==data['goal']
    assert not store.path('UNIT_ACCOUNT','formal').exists()
    # Other collected integration suites may already import the runtime module.
    assert {name for name in sys.modules if name.startswith('app.application.outfit_review') and name.endswith('.runtime')}==before_runtime


@pytest.mark.parametrize('kind',['manual','goal','real','unknown','foreign_layer','unconfirmed_layer','cycle','duplicate','unsafe_id','extra'])
def test_bad_facts_or_missing_declarations_fail_closed(env,kind):
    client,store,_=env;id=upload(client);data=body()
    if kind in ('manual','goal','real'):data[{'manual':'manual_confirmed','goal':'goal_confirmed','real':'real_photo_confirmed'}[kind]]=False
    if kind=='unknown':data['garments'][0]['colours']=dict(state='unknown',values=['red'])
    if kind=='foreign_layer':data['layers']=[dict(over='shirt1',under='foreign',wearer_confirmed=True)]
    if kind=='unconfirmed_layer':data['layers']=[dict(over='shirt1',under='lower2',wearer_confirmed=False)]
    if kind=='cycle':data['layers']=[dict(over='shirt1',under='lower2',wearer_confirmed=True),dict(over='lower2',under='shirt1',wearer_confirmed=True)]
    if kind=='duplicate':data['garments'][1]['id']='shirt1'
    if kind=='unsafe_id':data['garments'][1]['id']='../../other'
    if kind=='extra':data['source_file']='C:/private/secret'
    assert evaluate(client,id,data).status_code==422
    assert not store.path('UNIT_ACCOUNT','formal').exists()


def test_quick_exposure_cannot_become_formal_even_after_reupload_or_different_owner(env):
    client,store,_=env;id=upload(client);assert evaluate(client,id,body()).status_code==200
    new=upload(client);assert evaluate(client,new,body('formal')).status_code==409
    client.headers['Authorization']='Bearer '+security.issue_access_token('OTHER_UNIT')
    new=upload(client);assert evaluate(client,new,body('formal')).status_code==409
    assert not store.path('OTHER_UNIT','formal').exists()


def test_known_simulated_source_cannot_be_promoted_with_false_real_declarations(env,monkeypatch):
    client,store,_=env;id=upload(client);e=engine();bank=deepcopy(e.e3.sources())
    sheets=json.loads(bank['files']['CASE_FACT_SHEETS.json']['raw_utf8'])
    sheets['cases'][0]['image_sha256']=store.photo('UNIT_ACCOUNT',id)['original_sha256']
    bank['files']['CASE_FACT_SHEETS.json']['raw_utf8']=json.dumps(sheets)
    monkeypatch.setattr(e.e3,'sources',lambda:bank)
    assert evaluate(client,id,body('formal')).status_code==422
    assert not store.path('UNIT_ACCOUNT','formal').exists()


def test_formal_intake_never_leaks_before_two_part_as_or_credits_validation(env):
    client,store,_=env;id=upload(client);data=body('formal')
    response=evaluate(client,id,data);assert response.status_code==200,response.text
    assert response.json()['status']['released_outputs']==0 and 'candidate' not in response.json()
    assert evaluate(client,id,body()).status_code==409
    assert client.get('/api/v1/outfit-review-pilot/formal/REAL-DEV-01/intake').json()['actual_goal_text']==data['goal']
    add_reviewers(client)
    base='/api/v1/outfit-review-pilot/formal/REAL-DEV-01'
    assert client.post(base+'/release').status_code==422
    assert client.get(base+'/packets/R1').status_code==422
    assert client.post(base+'/submissions',json=submission('B')).status_code==422
    for reviewer in ('R1','R2'):
        assert client.post(base+'/submissions',json=submission(reviewer=reviewer)).status_code==200
    assert client.post(base+'/release').status_code==200
    packet=client.get(base+'/packets/R1').json()['text'];assert 'X\n' in packet and 'Y\n' in packet
    assert client.post(base+'/submissions',json=submission()).status_code==422
    assert client.post(base+'/submissions',json=submission('B')).status_code==200
    status=client.get('/api/v1/outfit-review-pilot/formal').json()
    assert not status['human_validation_passed'] and not status['data_collection_complete']
    assert status['part_b_submissions']==1 and 'comparisons' not in status
    packet_path=store.formal('UNIT_ACCOUNT').root/'reviewer_packets/REAL-DEV-01--R1.txt'
    packet_path.write_text('unit tamper',encoding='utf-8')
    assert client.get(base+'/packets/R1').status_code==422


@pytest.mark.parametrize('kind',['same_person','simulated','false_independence','exposed_a','unseen_b','missing_answers'])
def test_invalid_reviewer_or_submission_stays_incomplete(env,kind):
    client,store,_=env;id=upload(client);assert evaluate(client,id,body('formal')).status_code==200
    add_reviewers(client)
    if kind in ('same_person','simulated'):
        response=client.post('/api/v1/outfit-review-pilot/formal/reviewers',json=dict(reviewer_id='SIM_A' if kind=='simulated' else 'R3',person_ref='UNIT_PERSON1',actual_human=True,consent_to_review=True,source_reference='Unit duplicate'))
    else:
        value=submission('B' if kind=='unseen_b' else 'A')
        if kind=='false_independence':value['actual_independent_response']=False
        if kind=='exposed_a':value['seen_system_outputs']=True
        if kind=='unseen_b':value['seen_system_outputs']=False
        if kind=='missing_answers':value['answers']['style']['judgment']=''
        response=client.post('/api/v1/outfit-review-pilot/formal/REAL-DEV-01/submissions',json=value)
    assert response.status_code==422
    assert client.get('/api/v1/outfit-review-pilot/formal').json()['part_a_submissions']==0


def test_quick_does_not_change_existing_formal_records_and_preserves_production_module(env):
    client,store,_=env;id=upload(client);assert evaluate(client,id,body('formal')).status_code==200
    records={p:p.read_bytes() for p in store.formal('UNIT_ACCOUNT').root.rglob('*') if p.is_file()}
    other=upload(client,'gold');assert evaluate(client,other,body()).status_code==200
    assert all(path.read_bytes()==data for path,data in records.items())
    # Import boundaries stay CPU-only even while the model-spawn tripwire is armed.
    assert engine().__name__=='outfit_review_real_pilot'


def test_e5_quick_namespacing_preserves_old_result_and_exact_e3_outputs(env):
    client,store,_=env;id=upload(client);data=body();e=engine()
    old=store.path('UNIT_ACCOUNT','requests',id,e.digest(data),'result.json')
    store.save(old,dict(mode='quick',legacy_retained_control=True));before=old.read_bytes()
    result=evaluate(client,id,data).json()
    assert result['feedback']['version']=='quick-outfit-relationships-e6-0.1.0'
    assert old.read_bytes()==before
    key=e.digest(dict(quick_version=result['feedback']['version'],request=data))
    record=store.json(store.path('UNIT_ACCOUNT','requests',id,key,'quick-validation','examples','REAL-DEV-01.json'))
    baseline,candidate=e.assess_real(record['data'])
    assert result['baseline']==baseline and result['candidate']==candidate
    assert evaluate(client,id,data).json()==result


def test_e5_annotations_are_quick_only_and_formal_hashes_are_unchanged(env):
    client,store,_=env;id=upload(client);data=body('formal');e=engine()
    bad=deepcopy(data);bad['preview_options']={}
    assert evaluate(client,id,bad).status_code==422
    result=evaluate(client,id,data)
    assert result.status_code==200,result.text
    assert 'feedback' not in result.json()
    old_key=e.digest(data)
    assert store.path('UNIT_ACCOUNT','requests',id,old_key,'result.json').exists()
    status=client.get('/api/v1/outfit-review-pilot/formal').json()
    assert status['released_outputs']==0 and not status['human_validation_passed']


def test_e5_http_annotations_cannot_inject_verified_requirements_or_unknown_policies(env):
    client,store,_=env;id=upload(client);data=body()
    data['independent_fixture']='R01'
    assert evaluate(client,id,data).status_code==422
    data.pop('independent_fixture');data['preview_options']=dict(occasion_use='unapproved_event_policy')
    assert evaluate(client,id,data).status_code==422
    data['preview_options']=dict(occasion_use='informal_physical_activity');data['occasion']=''
    assert evaluate(client,id,data).status_code==422
    # A failed preview leaves the private source available for correction/retry.
    assert client.get('/api/v1/outfit-review-pilot/photos/'+id).status_code==200


def test_e6_rejects_stale_activity_binding_and_preserves_e5_cache_records(env):
    client,store,_=env;id=upload(client);data=body();e=engine()
    old_key=e.digest(dict(quick_version='quick-outfit-relationships-e5-0.1.0',request=data))
    old=store.path('UNIT_ACCOUNT','requests',id,old_key,'result.json')
    store.save(old,dict(mode='quick',retained_e5_control=True));before=old.read_bytes()
    data['preview_options']=dict(occasion_use='informal_physical_activity',occasion_use_source=data['occasion'])
    data['occasion']='A wedding reception'
    response=evaluate(client,id,data)
    assert response.status_code==422 and 'occasion text' in response.json()['detail']
    assert old.read_bytes()==before
    data['preview_options']=dict(occasion_use='unspecified',occasion_use_source=None)
    assert evaluate(client,id,data).status_code==200
    assert old.read_bytes()==before
