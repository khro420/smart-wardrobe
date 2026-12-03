"""Authenticated disposable assessments for the shopping reviewer."""
import os,pytest
from tests.test_shared_occasion_end_to_end import configure_review,image,review_body

@pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_CPU')!='true',reason='Explicit guarded CPU inference')
@pytest.mark.parametrize('question,style,context',[
 ('Is this outfit suitable for going shopping?','casual','everyday.shopping'),
 ('Is this outfit suitable for a job interview?','casual','professional.job_interview'),
 ('Is this outfit suitable for a presentation?','casual','academic.presentation'),
 ('Is this outfit suitable for attending a wedding as a guest?','smart casual','ceremony.wedding'),
 ('Is this outfit suitable for playing volleyball?','sporty','activity.sports_exercise'),
])
def test_authenticated_assessment(monkeypatch,tmp_path,question,style,context):
 from fastapi import FastAPI
 from fastapi.testclient import TestClient
 from app.application.outfit_review import review_dispatch
 from app.api import outfit_review_active_routes as routes
 from app.infrastructure.persistence.postgresql_repository import initialise_database
 from app.infrastructure.security import issue_access_token
 initialise_database();app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
 client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
 assert client.get('/api/v1/outfit-reviews/clothes/capabilities').status_code==401
 client.headers['Authorization']='Bearer '+issue_access_token('disposable-shopping-check')
 configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SHOPPING)
 root='/api/v1/outfit-reviews/clothes';p=client.post(root+'/photos',files={'file':('c.png',image(),'image/png')},data={'permission':'true'});assert p.status_code==201,p.text
 body=review_body(question,style);body['review_request_version']=review_dispatch.SHOPPING
 r=client.post(root+'/photos/'+p.json()['id']+'/evaluate',json=body);assert r.status_code==200,r.text
 v=r.json()['occasion_feedback'];assessment=v['review_assessment'];events=assessment['request']['occasions']
 assert v['version']=='active-review-request-feedback-1.5.2'
 assert [e['interpretation']['context'] for e in events]==[context]
 assert not assessment['request']['unresolved']
 assert v['presentation']['summary'] and v['presentation']['explanation'] and v['presentation']['improvement']
 if context=='academic.presentation':
  assert 'shirt' in v['presentation']['improvement'] and 'trousers' in v['presentation']['improvement']
 if context=='everyday.shopping':assert 'align' in v['presentation']['summary'].lower()


@pytest.mark.skipif(os.getenv('SMART_WARDROBE_FYP_GENUINE_CPU')!='true',reason='Explicit guarded CPU inference')
@pytest.mark.parametrize('question,unknown_style',[
 ('I must wear a collared shirt.',False),
 ('I must not wear a collared shirt.',False),
 ('Is this outfit suitable for a job interview?',True),
])
def test_authenticated_unknown_evidence(monkeypatch,tmp_path,question,unknown_style):
 from fastapi import FastAPI
 from fastapi.testclient import TestClient
 from app.application.outfit_review import review_dispatch
 from app.api import outfit_review_active_routes as routes
 from app.infrastructure.persistence.postgresql_repository import initialise_database
 from app.infrastructure.security import issue_access_token
 initialise_database();app=FastAPI();app.include_router(routes.router,prefix='/api/v1')
 client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000));client.headers['Authorization']='Bearer '+issue_access_token('disposable-shopping-unknown')
 configure_review(monkeypatch,tmp_path);monkeypatch.setenv(review_dispatch.OVERRIDE,review_dispatch.SHOPPING)
 root='/api/v1/outfit-reviews/clothes';photo=client.post(root+'/photos',files={'file':('c.png',image(),'image/png')},data={'permission':'true'});assert photo.status_code==201
 body=review_body(question,'casual');body['review_request_version']=review_dispatch.SHOPPING
 if unknown_style:body['garments'][1]['style']={'state':'unknown','values':[]}
 response=client.post(root+'/photos/'+photo.json()['id']+'/evaluate',json=body);assert response.status_code==200,response.text
 result=response.json()['occasion_feedback'];presentation=result['presentation']
 if unknown_style:
  assert 'partial' in presentation['summary'].lower() and 'unknown' in presentation['summary'].lower()
 else:
  assert result['review_assessment']['requirements'][0]['truth'] is None
  assert 'not verified' in presentation['explanation']
