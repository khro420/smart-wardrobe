"""Disposable API controls for the versioned multi-garment review."""
import os,pytest
from tests.test_shared_occasion_end_to_end import configure_review,image,review_body

@pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_CPU')!='true',reason='Explicit guarded CPU inference')
@pytest.mark.parametrize('question,style,mismatches',[
 ('Is this outfit suitable for a presentation?','casual',2),
 ('Is this outfit suitable for a job interview?','casual',2),
 ('Is this outfit suitable for a job interview?','smart casual',0),
])
def test_real_multi_garment_review(monkeypatch,tmp_path,question,style,mismatches):
 from fastapi import FastAPI
 from fastapi.testclient import TestClient
 from app.application.outfit_review import review_dispatch
 from app.api import outfit_review_active_routes as routes
 from app.infrastructure.persistence.postgresql_repository import initialise_database
 from app.infrastructure.security import issue_access_token
 initialise_database()
 app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
 client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
 assert client.get('/api/v1/outfit-reviews/clothes/capabilities').status_code==401
 client.headers['Authorization']='Bearer '+issue_access_token('disposable-fyp-reviewer')
 configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.MULTI)
 root='/api/v1/outfit-reviews/clothes';p=client.post(root+'/photos',files={'file':('c.png',image(),'image/png')},data={'permission':'true'});assert p.status_code==201
 b=review_body(question,style);b['review_request_version']=review_dispatch.MULTI
 r=client.post(root+'/photos/'+p.json()['id']+'/evaluate',json=b);assert r.status_code==200,r.text
 v=r.json()['occasion_feedback'];assert v['version']=='active-review-request-feedback-1.5.1'
 advice=[a for a in v['review_assessment']['appearance_evaluation'].get('advice',[]) if a.get('kind')=='hypothetical_category_level_style_option']
 assert len(advice)==mismatches
 if mismatches:
  assert 'shirt' in v['presentation']['improvement'] and 'trousers' in v['presentation']['improvement']
  assert all(a['owned_alternative'] is False and a['guarantee'] is False for a in advice)

def test_multi_style_advice_preserves_matching_unknown_and_protected(monkeypatch):
 from app.application.outfit_review import review_feedback_v151 as module
 from copy import deepcopy
 base={'dimensions':[{'dimension':'occasion','state':'tension'}], 'clarifications':[], 'restriction_bindings':[], 'advice':[{'kind':'hypothetical_category_level_style_option'}], 'policy_sha256':'old'}
 monkeypatch.setattr(module.parent,'evaluate',lambda *args:deepcopy(base))
 rule={'allowed_styles':['smart casual','formal'],'target':'smart casual','policy_sha256':'policy'}
 assessment={'requirements':[],'request':{'unresolved':[],'occasions':[{'interpretation':{'appearance_policy':rule}}]}}
 inventory=[{'id':'a','category':'shirt','role':'upper'},{'id':'b','category':'trousers','role':'lower'},{'id':'c','category':'jacket','role':'outerwear'}]
 values={('a','style'):['casual'],('b','style'):['smart_casual'],('c','style'):None}
 def fact(n,g,field,refs):
  return values[(g['id'],'style')] if field=='style' else [g[field]]
 monkeypatch.setattr(module.reference,'fact',fact)
 result=module.evaluate(assessment,inventory,{},{});advice=[a for a in result['advice'] if a.get('kind')=='hypothetical_category_level_style_option']
 assert [a['garment_ids'] for a in advice]==[['a']]
 assert 'trousers' not in result['improvement'] and 'jacket' not in result['improvement']
 base['restriction_bindings']=[{'state':'bound','garment_ids':['a']}]
 result=module.evaluate(assessment,inventory,{},{});assert 'trousers' not in result.get('improvement','')

def test_new_dispatch_keeps_historical_reader(monkeypatch):
 from app.application.outfit_review import review_dispatch,review_feedback_v15,review_feedback_v151
 monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.MULTI)
 assert review_dispatch.resolve(review_dispatch.CATEGORY)==(review_feedback_v15.build,review_feedback_v15.VERSION)
 assert review_dispatch.resolve(review_dispatch.MULTI)==(review_feedback_v151.build,review_feedback_v151.VERSION)
