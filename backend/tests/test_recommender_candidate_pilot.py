"""Authenticated candidate preview over disposable registered facts; no models."""
import json,time,uuid
from pathlib import Path
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from spacy.tokens import Doc
from spacy.lang.en import English
from app.application.recommendation import candidate_pilot as pilot
from app.development.mixed_wardrobe import semantic_model
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle)
from tests.test_description_persistence import body,read_row
from app.infrastructure.persistence import postgresql_repository as db
from app.infrastructure.workflow_runtime import configure_local_workflow

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_candidate_pilot_retained.json').read_text())
CASES={r['id']:r for r in BANK['cases']}

def document(row):
 ts=row['tokens'];return Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])

@pytest.fixture
def candidate(mixed,monkeypatch):
 client,old,pid,ids,_,_=mixed
 monkeypatch.setenv(pilot.ENV,'true');monkeypatch.setenv(pilot.stable.ENV,pilot.stable.PROFILE);monkeypatch.setenv('SMART_WARDROBE_DESCRIPTION_PROFILE','description_evidence_v1');configure_local_workflow()
 pilot.SESSIONS.clear();calls=[]
 def forbidden(*a,**k):raise AssertionError('No further pretrained execution authorized')
 monkeypatch.setattr(semantic_model,'load',forbidden);monkeypatch.setattr(semantic_model,'ready',forbidden)
 import spacy
 monkeypatch.setattr(spacy,'load',forbidden)
 def observe(raw):
  row=next(r for r in BANK['cases'] if r['raw']==raw);calls.append(row['id']);return document(row),deepcopy(row['evidence'])
 monkeypatch.setattr(pilot,'observe',observe)
 monkeypatch.setattr(pilot.stable,'_guarded_cpu',lambda f,*args:f(*args))
 local=TestClient(client.app,client=('127.0.0.1',50000));local.headers.update(dict(client.headers));local.headers['X-Wardrobe-Profile-Id']=pid
 garments=local.get('/api/v1/wardrobe/garments').json();upper=next(g for g in garments if g['category'] in ('short_sleeve_top','long_sleeve_top'));lower=next(g for g in garments if g['category']=='trousers')
 for g,operations in [(upper,{'primary_colour':{'kind':'set','value':'white'},'material':{'kind':'set','value':['cotton']},'neckline':{'kind':'set','value':'round'}}),(lower,{'primary_colour':{'kind':'set','value':'black'}})]:
  response=local.patch('/api/v1/wardrobe/garments/'+g['id'],json=body(g,operations));assert response.status_code==200,response.text
 yield local,pid,{**ids,'confirmed_upper':upper['id'],'confirmed_lower':lower['id']},calls
 pilot.SESSIONS.clear();local.close()

def command(ident,prior=None,key=None):
 return dict(action='message' if prior else 'start',request_text=CASES[ident]['raw'],submission_key=key or uuid.uuid4().hex,**(dict(session_id=prior['session_id'],revision=prior['revision']) if prior else {}))

def post(client,ident,prior=None,key=None):return client.post('/api/v1/recommendations/candidate',json=command(ident,prior,key))

def counts():
 with db.connection() as c:return {r[0]:c.execute('select count(*) from "'+r[0]+'"').fetchone()[0] for r in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}

def test_actual_registered_selection_followup_and_confirmation_are_read_only(candidate):
 client,pid,ids,calls=candidate;before=counts()
 cap=client.get('/api/v1/recommendations/candidate/capabilities');assert cap.status_code==200 and cap.json()['enabled']
 first=post(client,'P01');assert first.status_code==200,first.text
 value=first.json();assert value['recommendation']['status']=='Selected'
 assert value['source']=='owned_confirmed_registered_only' and not value['history_saved']
 assert {i['garment_id'] for i in value['recommendation']['items']}<={*ids.values()}
 assert ids['confirmed_upper'] in {i['garment_id'] for i in value['recommendation']['items']}
 assert any(p['attribute']=='material' for g in value['understanding']['known']['hard_conditions']['groups'] for p in g['conditions'])
 second=post(client,'P02',value);assert second.status_code==200,second.text
 final=post(client,'P03',second.json());assert final.status_code==200,final.text
 final=final.json();assert final['understanding']['status']=='ready'
 assert final['recommendation']['status']=='Selected'
 assert final['understanding']['known']['wishes']
 assert any(g['quantifier']=='none' for g in final['understanding']['known']['hard_conditions']['groups'])
 assert len(final['source_requests'])==3
 assert counts()==before and calls==['P01','P02','P03']


def test_role_clarification_preserves_registered_required_trousers(candidate):
 client,_,_,_=candidate
 pending=post(client,'P10');assert pending.status_code==200,pending.text
 p=pending.json();assert p['understanding']['status']=='pending' and p['recommendation'] is None
 result=post(client,'P11',p);assert result.status_code==200,result.text
 value=result.json();assert value['understanding']['status']=='ready'
 assert value['understanding']['known']['context']['role']=='candidate'
 assert any(p['attribute']=='primary_colour' and p['values']==['navy'] for g in value['understanding']['known']['hard_conditions']['groups'] for p in g['conditions'])


@pytest.mark.parametrize('ident',['P15','P16','P17'])
def test_unknown_requirements_do_not_select_or_invent_facts(candidate,ident):
 client,_,_,_=candidate;before=counts();r=post(client,ident)
 assert r.status_code==200,r.text
 assert r.json()['understanding']['status']=='pending' and r.json()['recommendation'] is None
 assert counts()==before


def test_duplicate_delivery_replays_without_reexecution_and_rejects_changed_content(candidate):
 client,_,_,calls=candidate;key=uuid.uuid4().hex
 first=post(client,'P01',key=key);assert first.status_code==200,first.text
 assert post(client,'P01',key=key).json()==first.json()
 assert calls==['P01']
 assert post(client,'P14',key=key).status_code==409
 assert calls==['P01']


def test_owner_profile_authentication_revision_and_context_choice_boundaries(candidate):
 client,pid,_,calls=candidate;r=post(client,'P10').json()
 bad=command('P11',r);bad['revision']='0'*64
 assert client.post('/api/v1/recommendations/candidate',json=bad).status_code==409
 assert client.post('/api/v1/recommendations/candidate',json=dict(action='confirm_context',session_id=r['session_id'],revision=r['revision'],context='social.meal',submission_key=uuid.uuid4().hex)).status_code==409
 assert calls==['P10']
 auth=client.headers.pop('Authorization')
 assert client.get('/api/v1/recommendations/candidate/capabilities').status_code==401
 assert post(client,'P01').status_code==401
 client.headers['Authorization']=auth
 other=str(uuid.uuid4());assert post(client,'P11',r).status_code==200
 client.headers['X-Wardrobe-Profile-Id']=other
 assert post(client,'P11',r).status_code in (403,404)


def test_changed_source_and_expired_sessions_never_reexecute(candidate):
 client,_,ids,calls=candidate;r=post(client,'P01').json()
 assert client.patch('/api/v1/wardrobe/garments/'+ids['confirmed_upper'],json={'name':'Changed owner label'}).status_code==200
 assert post(client,'P02',r).status_code==409
 assert calls==['P01']
 pilot.SESSIONS[r['session_id']]['expires']=time.monotonic()-1
 assert post(client,'P02',r).status_code==410
 assert calls==['P01']


def test_failure_rolls_back_ephemeral_state_without_an_automatic_retry(candidate,monkeypatch):
 client,_,_,calls=candidate;r=post(client,'P01').json();state=pilot.SESSIONS[r['session_id']];before=deepcopy(state['conversation'].view(state['view']['id']))
 real=pilot._present
 monkeypatch.setattr(pilot,'_present',lambda *a,**k:(_ for _ in ()).throw(RuntimeError('Synthetic display failure')))
 failed=post(client,'P02',r);assert failed.status_code==503,failed.text
 assert calls==['P01','P02']
 assert pilot.SESSIONS[r['session_id']]['view']['revision']==r['revision']
 assert state['conversation'].view(state['view']['id'])==before
 monkeypatch.setattr(pilot,'_present',real)
 assert post(client,'P02',r).status_code==200


def test_disabled_busy_and_foreign_peer_fail_closed(candidate,monkeypatch):
 client,_,_,calls=candidate
 monkeypatch.setenv(pilot.ENV,'false');assert post(client,'P01').status_code==404
 monkeypatch.setenv(pilot.ENV,'true')
 pilot.LOCK.acquire()
 try:assert post(client,'P01').status_code==409
 finally:pilot.LOCK.release()
 foreign=TestClient(client.app,client=('192.0.2.1',50000));foreign.headers.update(dict(client.headers))
 assert foreign.get('/api/v1/recommendations/candidate/capabilities').status_code==404
 foreign.close();assert not calls


@pytest.mark.parametrize('stage',['admission','independent_verification'])
def test_admission_or_independent_failure_accepts_no_result_and_never_retries(candidate,monkeypatch,stage):
 client,_,_,calls=candidate;before=counts()
 if stage=='admission':
  def refuse(*a):raise pilot.stable.FixtureError('SemanticResourceUnavailable',503)
  monkeypatch.setattr(pilot.stable,'_guarded_cpu',refuse)
 else:
  original=pilot.soft_selection.select
  def divergent(*a,**kw):
   result=original(*a,**kw)
   if kw.get('independent'):result=deepcopy(result);result['synthetic_disagreement']=True
   return result
  monkeypatch.setattr(pilot.soft_selection,'select',divergent)
 response=post(client,'P01')
 assert response.status_code==(503 if stage=='admission' else 409)
 assert calls==([] if stage=='admission' else ['P01'])
 assert not pilot.SESSIONS and counts()==before and not pilot.LOCK.locked()


def test_caller_cannot_supply_interpretation_inventory_or_selected_outfit(candidate):
 client,_,_,calls=candidate
 for field in ('catalog','interpretation','selected','owner','evidence'):
  assert client.post('/api/v1/recommendations/candidate',json={**command('P01'),field:{}}).status_code==422
 assert not calls


def test_explicit_close_releases_only_temporary_testing_state(candidate):
 client,_,_,calls=candidate;before=counts();r=post(client,'P01').json()
 assert client.delete('/api/v1/recommendations/candidate/'+r['session_id']).status_code==204
 assert not pilot.SESSIONS and counts()==before
 assert post(client,'P02',r).status_code==410 and calls==['P01']


def test_candidate_browser_against_disposable_authenticated_routes(candidate,tmp_path,monkeypatch):
 import os,socket,threading,subprocess
 if os.getenv('SMART_WARDROBE_CANDIDATE_BROWSER')!='true':pytest.skip('Explicit disposable browser run only')
 import uvicorn
 client,pid,_,_=candidate;before=counts()
 sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
 server=uvicorn.Server(uvicorn.Config(client.app,host='127.0.0.1',port=port,lifespan='off',log_level='warning'))
 thread=threading.Thread(target=server.run,daemon=True);thread.start()
 try:
  for _ in range(100):
   if server.started:break
   time.sleep(.05)
  assert server.started
  auth=tmp_path/'AUTH.private.json';auth.write_text(json.dumps(dict(token=client.headers['Authorization'].split(' ',1)[1],profile_id=pid)))
  env={**os.environ,'SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN':f'http://127.0.0.1:{port}','SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH':str(auth)}
  output=Path(env['SMART_WARDROBE_CANDIDATE_EVIDENCE']);front=Path(__file__).resolve().parents[2]/'frontend';run_id=uuid.uuid4().hex[:8]
  run=subprocess.run(['npx.cmd','playwright','test','--config=playwright.recommender-comprehensive.config.ts','--grep','candidate testing uses','--output',str(output/('candidate-browser-'+run_id))],cwd=front,env=env,text=True,capture_output=True,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  (output/('CANDIDATE_BROWSER_'+run_id+'.log')).write_text(run.stdout+run.stderr,encoding='utf8')
  assert run.returncode==0,run.stdout+run.stderr
  assert counts()==before
 finally:
  server.should_exit=True;thread.join(timeout=10);assert not thread.is_alive()
