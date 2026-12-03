import os,pytest
from tests.test_shared_occasion_end_to_end import configure_review,image,review_body
@pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_CPU')!='true',reason='Explicit guarded CPU inference')
@pytest.mark.parametrize('question',["I must wear a collared shirt.","I must wear a collarless shirt.","I must not wear a collared shirt.","I need a shirt that is not collared."])
def test_real(monkeypatch,tmp_path,question):
 from fastapi import FastAPI
 from fastapi.testclient import TestClient
 from app.application.outfit_review import review_dispatch
 from app.api import outfit_review_active_routes as routes
 app=FastAPI();app.include_router(routes.router,prefix='/api/v1');app.dependency_overrides[routes.owner]=lambda:'disposable';app.dependency_overrides[routes.local_transport]=lambda:None
 client=TestClient(app,base_url='http://localhost');configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.CATEGORY)
 root='/api/v1/outfit-reviews/clothes';p=client.post(root+'/photos',files={'file':('c.png',image(),'image/png')},data={'permission':'true'});assert p.status_code==201
 b=review_body(question,'casual');b['review_request_version']=review_dispatch.CATEGORY
 r=client.post(root+'/photos/'+p.json()['id']+'/evaluate',json=b);assert r.status_code==200,r.text
 v=r.json()['occasion_feedback']
 assert v['review_assessment']['requirements'][0]['truth'] is None
 assert 'not verified' in v['presentation']['explanation']
