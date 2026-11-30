"""Focused source/evidence regressions. Authored controls, no fresh inference."""
import copy,json,uuid,os
from dataclasses import replace,asdict
from pathlib import Path
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from tests.test_fashion_compatibility_v2 import frozen,scope
from app.application.recommendation.practical_evidence import PracticalEvidence
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
from app.domain.value_objects.saved_attribute_evidence import SavedAttributeEvidence,style_digest
from app.shared_contracts.confirmed_garment_snapshot import GarmentPaletteEntry
from app.development.mixed_wardrobe import core,semantic_model
from app.development.mixed_wardrobe import semantic_practical as language
from app.domain.value_objects.attribute_conditions import AttributeRequestError
from tests.recommender_quality_replay import install
from tests.test_semantic_appearance import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post)

def source(colour='#040407',style=('casual','sporty')):
 row=copy.deepcopy(frozen()[0]);g=replace(row.snapshot,primary_colour=colour,style_tags=style,colour_palette=(GarmentPaletteEntry(colour,.6),GarmentPaletteEntry('#101010',.37)))
 from app.application.wardrobe.description_normalizer import normalise_field
 from app.application.wardrobe.description_policy import DescriptionPolicy
 policy=DescriptionPolicy.load()
 d=dict(fields={f:normalise_field(f,v,policy,category=g.category,media_id=g.preferred_media_id).to_dict() for f,v in [('primary_colour',colour),('style',list(style))]})
 audit=SavedAttributeEvidence('Known','owner_supplied','authenticated_garment_edit','2026-11-12T12:00:00+00:00',style_digest(style),g.category,g.preferred_media_id,g.user_id)
 return replace(g,saved_attribute_evidence=audit),d

@pytest.mark.parametrize('value',['#040407','#171718','#000014'])
def test_dark_measured_palette_has_derived_black_family_without_changing_hex(value):
 g,d=source(value);policy=PracticalEvidence.load();before=copy.deepcopy(d)
 result=policy.fact(g,d,'primary_colour','in',policy.primary_classifier())
 assert result.state=='Known' and result.values==('black',) and result.source=='registered_dark_palette_family_v1'
 assert result.revision and d==before and g.primary_colour==value
 assert AttributeEvidencePolicy.load().automatic_primary_colour(g,d).state!='Known'

@pytest.mark.parametrize('failure',['partial_palette','low_primary','wrong_primary','stale','foreign_media','invalid','uncertain','chromatic'])
def test_dark_mapping_never_bypasses_original_source_admission(failure):
 g,d=source()
 if failure=='partial_palette':g=replace(g,colour_palette=(GarmentPaletteEntry(g.primary_colour,.6),))
 elif failure=='low_primary':g=replace(g,colour_palette=(GarmentPaletteEntry(g.primary_colour,.3),GarmentPaletteEntry('#101010',.7)))
 elif failure=='wrong_primary':g=replace(g,colour_palette=(GarmentPaletteEntry('#020202',.97),))
 elif failure=='stale':d['fields']['primary_colour']['state']='Stale'
 elif failure=='foreign_media':d['fields']['primary_colour']['binding']['media_id']='other'
 elif failure=='invalid':g=replace(g,invalid_attributes=('colour_palette',))
 elif failure=='uncertain':d['fields']['primary_colour']['state']='Unsure'
 else:g=replace(g,primary_colour='#303060',colour_palette=(GarmentPaletteEntry('#303060',.97),))
 assert PracticalEvidence.load().automatic_primary_colour(g,d).state!='Known'

def test_current_owner_supplied_style_reused_without_promoting_generic_acceptance():
 g,d=source();p=PracticalEvidence.load();before=copy.deepcopy(d)
 f=p.fact(g,d,'style','contains_any',p.primary_classifier())
 assert f.state=='Known' and set(f.values)=={'casual','sporty'} and f.source=='existing_owner_supplied_style_record'
 assert d==before and d['fields']['style']['selected']['origin']=='legacy_selected_unverified'

@pytest.mark.parametrize('failure',['absent','model','wrong_owner','wrong_value','wrong_media','typed_unsure','unknown_member','withdrawn'])
def test_style_source_failures_and_explicit_uncertainty_never_promoted(failure):
 g,d=source();a=g.saved_attribute_evidence
 if failure=='absent':g=replace(g,saved_attribute_evidence=SavedAttributeEvidence())
 elif failure=='model':g=replace(g,saved_attribute_evidence=replace(a,origin='adapter_output',contributor='garment_adapter'))
 elif failure=='wrong_owner':g=replace(g,saved_attribute_evidence=replace(a,owner_id='foreign'))
 elif failure=='wrong_value':g=replace(g,style_tags=('formal',))
 elif failure=='wrong_media':g=replace(g,preferred_media_id='other')
 elif failure=='typed_unsure':d['fields']['style']['state']='Unsure'
 elif failure=='withdrawn':d['fields']['style']['selected']['origin']='owner_selected';d['fields']['style']['state']='Absent'
 else:
  g=replace(g,style_tags=('sporty','invented'),saved_attribute_evidence=replace(a,value_sha256=style_digest(('sporty','invented'))))
 p=PracticalEvidence.load();assert p.fact(g,d,'style','contains_any',p.primary_classifier()).state!='Known'

def test_existing_style_aliases_remain_bound_to_the_complete_authenticated_set():
 g,d=source(style=('smart_casual','formal'));p=PracticalEvidence.load()
 f=p.fact(g,d,'style','contains_any',p.primary_classifier())
 assert f.state=='Known' and f.values==('formal','smart casual')
 from app.application.recommendation.practical_evidence import practical_mapper
 mapped=practical_mapper().classify(g).style
 assert mapped.state=='Known' and set(mapped.values)==set(f.values)
 assert g.saved_attribute_evidence.current(g) and g.style_tags==('smart_casual','formal')

def shopping_doc(raw):
 # Explicitly authored dependency regression; no claim of actual parser output.
 words=['i',"'m",'going','shopping','with','my','friends']
 return Doc(English().vocab,words=words,spaces=[False,True,True,True,True,True,False],heads=[2,2,2,2,2,6,4],deps=['nsubj','aux','ROOT','xcomp','prep','poss','pobj'],pos=['PRON','AUX','VERB','VERB','ADP','PRON','NOUN'],tags=['PRP','VBP','VBG','VBG','IN','PRP$','NNS'],lemmas=['I','be','go','shop','with','my','friend'])

def test_shopping_companion_is_source_detail_not_a_second_occasion_or_requirement(monkeypatch):
 from app.application.nlp.compositional_input_v1 import normalize
 from app.development.mixed_wardrobe import semantic_structured
 raw="I'm going shopping with my friends";doc=shopping_doc(raw)
 assert doc.text==normalize(raw)['normalized_text']
 monkeypatch.setattr(semantic_model,'ready',lambda:True);monkeypatch.setattr(semantic_model,'load',lambda:(lambda _:doc,None,None))
 monkeypatch.setattr(semantic_structured,'select',lambda a:dict(grounded_candidates=[a['context']],prediction=a['context'],unrestricted_prediction='everyday.shopping'))
 p=language.propose(raw);d=language.document(raw,p)
 assert p['analysis']['context']=='everyday.shopping' and not d['hard_intent']
 assert p['analysis']['context_details'][0]['value']=='friend'
 assert p['analysis']['context_details'][0]['used_for_ranking'] is False

def test_practical_registered_results_persist_feedback_and_preserve_historical_reader(mixed,monkeypatch):
 from app.application.recommendation import registered_recommendations as dispatch,registered_recommendations_v2 as old,registered_recommendations_v3 as new
 from app.api.assistant_models import AssistantRecommendationCreate
 client,legacy,pid,ids,_,_=mixed;owner=legacy.catalog['owner_id'];install(monkeypatch)
 monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE)
 monkeypatch.setattr(dispatch,'guarded_propose',old.language.propose);monkeypatch.setattr(dispatch,'guarded_document',old.language.document)
 monkeypatch.setattr(new,'guarded_propose',new.language.propose);monkeypatch.setattr(new,'guarded_document',new.language.document)
 raw='I need black trousers.';key=uuid.uuid4().hex
 body=AssistantRecommendationCreate(request_text=raw,submission_key=key,wearer_profile_id=pid)
 first,status=old.submit(owner,body,pid);assert status==201
 monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true')
 # Exercise the retained 1.2.0 path explicitly; later current revisions keep
 # this historical reader rather than rewriting its original contract.
 monkeypatch.setattr(dispatch,'active',lambda:new)
 assert post(client,pid,raw,key).json()['id']==first['id']
 current=post(client,pid,raw);assert current.status_code==201,current.text
 value=current.json();assert value['provenance'][new.KEY]['version']==new.VERSION
 rid=value['id'];store=new.RegisteredStore()
 for verdict in ('like','dislike','clear'):
  result=client.put('/api/v1/recommendations/'+rid+'/feedback',json=dict(wearer_profile_id=pid,verdict=verdict),headers={'X-Wardrobe-Profile-Id':pid})
  assert result.status_code==200,result.text
  saved=client.get('/api/v1/recommendations/'+rid+'/feedback',params={'wearer_profile_id':pid},headers={'X-Wardrobe-Profile-Id':pid})
  assert saved.json()['verdict']==(None if verdict=='clear' else verdict)
  fresh=post(client,pid,raw);assert fresh.status_code==201,fresh.text
  proof=fresh.json()['provenance'][new.KEY];key_out=value['provenance'][new.KEY]['decision']['selected']['key']
  votes=proof['personalization']['feedback'];match=next((v for v in votes if v['outfit']==key_out),None)
  assert (match['verdict'] if match else None)==(None if verdict=='clear' else verdict)
  from app.application.recommendation.decision_score_codec import score_from_json
  score=score_from_json(json.dumps(proof['decision']['selected']['score']))
  chosen_vote=next((v['verdict'] for v in votes if v['outfit']==proof['decision']['selected']['key']),None)
  assert score.preference.feedback==chosen_vote
  if chosen_vote is not None:assert score.preference.contribution==int(chosen_vote=='like')
  # Stored old score/result never changes when the new preference changes.
  assert client.get('/api/v1/chats/'+value['chat_id'],headers={'X-Wardrobe-Profile-Id':pid}).json()['recommendation']['score_metadata']==value['score_metadata']
 assert dispatch._reader(old.VERSION) is old and dispatch._reader(new.VERSION) is new


def test_interview_default_is_an_explicit_ranking_target_not_verified_compliance(monkeypatch):
 from app.application.recommendation.practical_evidence import interview_objective
 from app.application.recommendation.context_relevance_policy import ContextRelevancePolicy
 from app.development.mixed_wardrobe import context_selection
 from app.application.recommendation.quality_policy import QualityFashion
 from app.application.recommendation.selection_assessment import AssessmentRanking,assess
 install(monkeypatch);raw="I'm a candidate for a job interview."
 doc=language.document(raw,language.propose(raw));request=core.restore_request(doc['evaluation_request'])
 initial=ContextRelevancePolicy.load(bundle_id='context_18_v1').resolve(request)
 assert initial.objective is None
 result=interview_objective(request,initial)
 assert result.objective.target=='smart casual' and result.objective.authority=='prototype_convention'
 monkeypatch.setattr(core,'rows_from_catalog',lambda *_:frozen())
 rank=AssessmentRanking(dict(recent=[],feedback=[]))
 decision=context_selection.select(scope(),raw,'wearer',_interpret=lambda _:doc,_fashion=QualityFashion,_quality=rank,_objective=interview_objective)
 independent=context_selection.select(scope(),raw,'wearer',_interpret=lambda _:doc,_fashion=QualityFashion,_quality=AssessmentRanking(dict(recent=[],feedback=[])),_objective=interview_objective,independent=True)
 assert decision==independent and decision['status']=='Selected'
 summary=assess(decision,rank)
 assert summary['target']=='smart casual' and summary['actual_occasion_suitability']=='not_independently_established'
 assert 'not a verified judgment' in summary['explanation'] or 'not proof of suitability' in summary['explanation'] or summary['kind']=='ranking_tradeoff'


def test_style_aliases_are_reconstructed_by_independent_eligibility_gate(monkeypatch):
 from app.application.recommendation.quality_context import QualityEvaluatorSpecification
 from app.application.recommendation.general_context_evaluator import EvaluatorSpecification,evaluator_selector,construct_evaluator
 from app.development.mixed_wardrobe import context_selection
 from app.application.recommendation.quality_policy import QualityFashion
 from app.application.recommendation.selection_assessment import AssessmentRanking
 install(monkeypatch);raw="I'm a candidate for a job interview."
 doc=language.document(raw,language.propose(raw))
 rows=tuple(replace(r,snapshot=replace(r.snapshot,style_tags=('smart_casual','formal'))) for r in frozen())
 monkeypatch.setattr(core,'rows_from_catalog',lambda *_:rows)
 def rank():
  r=AssessmentRanking(dict(recent=[],feedback=[]));r.mapper_profile='registered_practical_style_aliases_v1';return r
 a=context_selection.select(scope(),raw,'wearer',_interpret=lambda _:doc,_fashion=QualityFashion,_quality=rank())
 b=context_selection.select(scope(),raw,'wearer',_interpret=lambda _:doc,_fashion=QualityFashion,_quality=rank(),independent=True)
 assert a==b and a['status']=='Selected'
 spec=QualityEvaluatorSpecification(EvaluatorSpecification.current('context_18_v1',interview_default=True),mapper_profile='registered_practical_style_aliases_v1')
 first=spec.construct();second=construct_evaluator(evaluator_selector(first))
 assert first is not second and first.mapper is not second.mapper
 assert first.mapper.classify(rows[0].snapshot)==second.mapper.classify(rows[0].snapshot)
 with pytest.raises(ValueError):replace(spec,mapper_profile='unapproved').construct()


def test_practical_website_on_private_registered_copy(mixed,monkeypatch,tmp_path):
 """Opt-in owned-source copy, disposable auth/DB, no original writes or models."""
 if os.getenv('SMART_WARDROBE_PRACTICAL_BROWSER')!='true':pytest.skip('Explicit private registered-wardrobe browser run only')
 import sqlite3,hashlib,hmac,threading,time,socket,subprocess
 import uvicorn
 from fastapi.testclient import TestClient
 from app.infrastructure.persistence import postgresql_repository as db
 from app.infrastructure.media import protected_media_store as media
 from app.infrastructure import security
 from app.infrastructure.workflow_runtime import configure_local_workflow
 from app.application.recommendation import registered_recommendations as dispatch,registered_recommendations_v1 as v1,registered_recommendations_v2 as v2,registered_recommendations_v3 as v3
 live=Path(os.environ['SMART_WARDROBE_PRACTICAL_SOURCE_DB']).resolve();scratch=tmp_path/'registered-copy.db'
 with sqlite3.connect(live.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(scratch) as dst:src.backup(dst)
 monkeypatch.setattr(db,'DATABASE_PATH',scratch);monkeypatch.setattr(media,'MEDIA_DIR',Path(os.environ['SMART_WARDROBE_PRACTICAL_SOURCE_MEDIA']).resolve())
 # Auth tokens for this test cannot authenticate against the live service.
 # Proof verification retains the original secret only inside this process.
 proof_secret=os.environ['SMART_WARDROBE_PRACTICAL_PROOF_SECRET']
 monkeypatch.setattr(security,'TOKEN_SECRET','disposable-practical-auth-'+uuid.uuid4().hex)
 for module in (v1,v2,v3):
  original=module.RegisteredStore.__init__
  def init(self,original=original):
   original(self);self.secret=hmac.new(proof_secret.encode(),b'registered-wardrobe-key-v1',hashlib.sha256).digest()
  monkeypatch.setattr(module.RegisteredStore,'__init__',init)
 monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true')
 monkeypatch.setenv('SMART_WARDROBE_DESCRIPTION_PROFILE','description_evidence_v1');configure_local_workflow()
 from app.application.ports.chat_history_runtime import configure_chat_history_service
 from app.application.chat_history.chat_history_service import ChatHistoryService
 from app.infrastructure.persistence.chat_history_query_adapter import SqliteChatHistoryQuery
 configure_chat_history_service(ChatHistoryService(SqliteChatHistoryQuery(scratch)))
 install(monkeypatch)
 from tests.recommender_quality_replay import annotations
 from app.development.mixed_wardrobe import semantic_structured
 raw="I'm going shopping with my friends";normalized=language.source.normalize(raw)['normalized_text']
 annotations()[normalized]=shopping_doc(raw)
 old_select=semantic_structured.select
 actual={}
 if os.getenv('SMART_WARDROBE_PRACTICAL_ACTUAL_NLP')=='true':
  root=Path(os.environ['SMART_WARDROBE_PRACTICAL_EVIDENCE'])
  assert json.loads((root/'TARGETED_COMPLETED.json').read_text())['passed']==3
  frozen=json.loads((root/'TARGETED_FREEZE_FINAL.json').read_text());assert frozen['grammar']==language.identity()
  for ident in ('shopping','sporty','black_trousers'):
   result=json.loads((root/('TARGETED_'+ident+'.json')).read_text())
   for parsed in result['syntax']:
    ts=parsed['tokens'];annotations()[parsed['source']]=Doc(English().vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
   actual[result['proposal']['analysis']['normalization']['normalized_text']]=result['proposal']['selection']
 monkeypatch.setattr(semantic_structured,'select',lambda a:copy.deepcopy(actual[a['normalization']['normalized_text']]) if a['normalization']['normalized_text'] in actual else dict(grounded_candidates=['everyday.shopping'],prediction='everyday.shopping',unrestricted_prediction='everyday.shopping') if a['normalization']['normalized_text']==normalized else old_select(a))
 monkeypatch.setattr(v3,'guarded_propose',v3.language.propose);monkeypatch.setattr(v3,'guarded_document',v3.language.document)
 monkeypatch.setattr(dispatch,'guarded_document',v2.language.document)
 with db.connection() as c:
  p=c.execute("select p.* from wardrobe_profiles p where p.status='active' and p.is_default=1 and exists(select 1 from garments g where g.user_id=p.user_id) order by p.id").fetchone()
  owner,pid=p['user_id'],p['id']
 app=mixed[0].app
 with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
 server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',log_level='warning'))
 thread=threading.Thread(target=server.run,daemon=True);thread.start()
 try:
  for _ in range(150):
   if server.started:break
   time.sleep(.05)
  assert server.started
  auth=tmp_path/'AUTH.private.json';auth.write_text(json.dumps(dict(token=security.issue_access_token(owner),profile_id=pid)))
  output=Path(os.environ['SMART_WARDROBE_PRACTICAL_EVIDENCE']);run_id=uuid.uuid4().hex[:8]
  env={**os.environ,'SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN':f'http://127.0.0.1:{port}','SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH':str(auth)}
  run=subprocess.run(['npx.cmd','playwright','test','--config=playwright.recommender-comprehensive.config.ts','--grep','reported practical requests','--output',str(output/('registered-browser-'+run_id))],cwd=Path(__file__).resolve().parents[2]/'frontend',env=env,text=True,capture_output=True,timeout=280,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  (output/('REGISTERED_BROWSER_'+run_id+'.log')).write_text(run.stdout+run.stderr,encoding='utf8')
  assert run.returncode==0,run.stdout+run.stderr
 finally:server.should_exit=True;thread.join(timeout=15);assert not thread.is_alive()
