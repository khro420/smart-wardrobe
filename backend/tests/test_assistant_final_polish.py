"""Focused deterministic controls; authored syntax is not fresh NLP evidence."""
import copy,json,uuid
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.development.mixed_wardrobe import semantic_general as language,semantic_model,semantic_structured
from tests.test_recommender_practical_fixes import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,install,post)

def indefinite_doc(text,*,modifier=None,negative=False):
 words=text.lower().rstrip('.?!').split()
 root=next(i for i,w in enumerate(words) if w in ('suggest','recommend','choose','pick','find','give','need','want'))
 obj=next(i for i,w in enumerate(words) if w in ('anything','something'))
 heads=[];deps=[];pos=[];lemmas=[]
 for i,w in enumerate(words):
  head,dep,p=i,'ROOT','VERB'
  if i==root:pass
  elif i==obj:head,dep,p=root,'dobj','PRON'
  elif w in ('please',):head,dep,p=root,'intj','INTJ'
  elif w in ('you','he','she','i'):head,dep,p=root,'nsubj','PRON'
  elif w in ('can','could','would','do'):head,dep,p=root,'aux','AUX'
  elif w in ('not',):head,dep,p=root,'neg','PART'
  elif w=='me':head,dep,p=root,'dative','PRON'
  elif w in ('to',):head,dep,p=i+1,'aux','PART'
  elif w=='wear':head,dep,p=obj,'relcl','VERB'
  elif w==modifier:head,dep,p=obj,'amod','ADJ'
  else:head,dep,p=root,'dep','NOUN'
  heads.append(head);deps.append(dep);pos.append(p);lemmas.append(w)
 return Doc(English().vocab,words=words,spaces=[True]*(len(words)-1)+[False],heads=heads,deps=deps,pos=pos,lemmas=lemmas)

@pytest.mark.parametrize('raw',['Suggest anything','Recommend something','Please choose something','Could you suggest anything','Pick something to wear','Give me anything','I need something to wear','I want something'])
def test_general_object_preserves_neutral_request(monkeypatch,raw):
 doc=indefinite_doc(raw)
 monkeypatch.setattr(semantic_model,'ready',lambda:True)
 monkeypatch.setattr(semantic_model,'load',lambda:(lambda _:doc,None,None))
 monkeypatch.setattr(semantic_structured,'select',lambda a:dict(grounded_candidates=[],prediction='none',unrestricted_prediction=None))
 proposal=language.propose(raw);result=language.document(raw,proposal)
 assert proposal['source_text']==raw and result['semantic_metadata']['intent_route']=='neutral_outfit'
 assert not result['hard_intent'] and not result['optional'] and proposal['analysis']['context']=='none'

@pytest.mark.parametrize('raw,modifier',[('Suggest anything waterproof','waterproof'),('Suggest anything unless it rains',None),('Do not suggest anything',None),('He could suggest anything',None)])
def test_indefinite_does_not_swallow_unknown_conditions_or_other_actors(monkeypatch,raw,modifier):
 doc=indefinite_doc(raw,modifier=modifier)
 monkeypatch.setattr(semantic_model,'ready',lambda:True);monkeypatch.setattr(semantic_model,'load',lambda:(lambda _:doc,None,None))
 with pytest.raises(ValueError):language.propose(raw)

def test_retained_mandatory_conditions_are_unchanged(monkeypatch):
 from tests.recommender_quality_replay import install
 install(monkeypatch)
 for raw in ('I need black trousers.','I want to look sporty.'):
  doc=language.document(raw,language.propose(raw))
  assert doc['hard_intent'] and not any(u.get('reason')=='unrestricted_outfit_object' for u in doc['semantic_metadata'].get('source_details',[]))

def test_exact_archived_identity_does_not_accept_missing_or_changed_resources():
 from app.application.recommendation.registered_archive_resources import accepts_resources
 from pathlib import Path
 old=json.loads(Path('app/application/recommendation/config/registered_general_historical_resources.v1.json').read_text())['resources']
 for version,value in old.items():
  assert accepts_resources(value,{},version)
  changed=copy.deepcopy(value);changed['grammar_sha256']='changed'
  assert not accepts_resources(changed,{},version)
 assert not accepts_resources(None,{},'unknown')

def test_saved_votes_are_exact_combination_and_response_bound(mixed,monkeypatch):
 from app.application.recommendation import registered_recommendations as dispatch,registered_recommendations_v4 as current
 from app.infrastructure.persistence import postgresql_repository as db
 client,legacy,pid,*_=mixed;install(monkeypatch)
 monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true')
 monkeypatch.setattr(current,'guarded_propose',current.language.propose);monkeypatch.setattr(current,'guarded_document',current.language.document)
 first=post(client,pid,'I need black trousers.');assert first.status_code==201,first.text
 value=first.json();rid=value['id'];owner=legacy.catalog['owner_id']
 def read(id):return client.get(f'/api/v1/recommendations/{id}/feedback',params={'wearer_profile_id':pid},headers={'X-Wardrobe-Profile-Id':pid})
 initial=read(rid);assert initial.json()==dict(verdict=None,scope='exact_complete_outfit',recommendation_id=rid,wearer_profile_id=pid)
 # A rank score or merely viewing/saving the result never supplies a vote.
 assert read(rid).json()['verdict'] is None
 vote=client.put(f'/api/v1/recommendations/{rid}/feedback',json=dict(wearer_profile_id=pid,verdict='like'),headers={'X-Wardrobe-Profile-Id':pid})
 assert vote.status_code==200 and vote.json()['recommendation_id']==rid
 second=post(client,pid,'I need black trousers.').json();key=value['provenance'][current.KEY]['decision']['selected']['key']
 second_key=second['provenance'][current.KEY]['decision']['selected']['key']
 assert read(second['id']).json()['verdict']==('like' if second_key==key else None)
 # Explicit alternative retains required facts but has its own exact key.
 action=value['registered_continuation']['next_action']
 alt=post(client,pid,'I need black trousers.',action['submission_key'],refinement=action['refinement'])
 assert alt.status_code==201,alt.text
 assert alt.json()['provenance'][current.KEY]['decision']['selected']['key']!=key
 assert read(alt.json()['id']).json()['verdict'] is None
 assert read(alt.json()['id']).json()['recommendation_id']==alt.json()['id']
 assert client.get(f'/api/v1/recommendations/{rid}/feedback',params={'wearer_profile_id':str(uuid.uuid4())}).status_code in (403,404,409)

def test_general_actual_browser(mixed,monkeypatch,tmp_path):
 import os
 if os.getenv('SMART_WARDROBE_POLISH_BROWSER')!='true':pytest.skip('Opt-in disposable browser check only')
 import socket,threading,time,subprocess
 from pathlib import Path
 import uvicorn
 from app.application.recommendation import registered_recommendations as dispatch,registered_recommendations_v4 as current
 from tests.recommender_quality_replay import annotations
 from app.infrastructure import security
 client,legacy,pid,*_=mixed;install(monkeypatch)
 monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true')
 monkeypatch.setattr(current,'guarded_propose',current.language.propose);monkeypatch.setattr(current,'guarded_document',current.language.document)
 for raw in ('Suggest anything','Recommend something','Please choose something'):
  annotations()[current.language.source.normalize(raw)['normalized_text']]=indefinite_doc(raw)
 original_select=semantic_structured.select
 monkeypatch.setattr(semantic_structured,'select',lambda a:dict(grounded_candidates=[],prediction='none',unrestricted_prediction=None) if any(c['reason']=='unrestricted_outfit_object' for c in a['coverage']) and a['context']=='none' else original_select(a))
 with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
 server=uvicorn.Server(uvicorn.Config(client.app,host='127.0.0.1',port=port,lifespan='off',log_level='warning'))
 worker=threading.Thread(target=server.run,daemon=True);worker.start()
 try:
  for _ in range(150):
   if server.started:break
   time.sleep(.05)
  assert server.started
  auth=tmp_path/'AUTH.private.json';auth.write_text(json.dumps(dict(token=security.issue_access_token(legacy.catalog['owner_id']),profile_id=pid)),encoding='utf8')
  env={**os.environ,'SMART_WARDROBE_POLISH_ORIGIN':f'http://127.0.0.1:{port}','SMART_WARDROBE_POLISH_AUTH':str(auth)}
  run=subprocess.run(['npx.cmd','playwright','test','--config=playwright.final-ui.config.ts','--grep','general requests through actual disposable'],cwd=Path(__file__).resolve().parents[2]/'frontend',env=env,capture_output=True,text=True,timeout=200,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  output=Path(os.environ['SMART_WARDROBE_FINAL_UI_EVIDENCE']);(output/'ACTUAL_ROUTES_BROWSER.log').write_text(run.stdout+run.stderr,encoding='utf8')
  assert run.returncode==0,run.stdout+run.stderr
 finally:server.should_exit=True;worker.join(timeout=15);assert not worker.is_alive()
