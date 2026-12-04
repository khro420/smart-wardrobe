"""Timing checks on a disposable backup; no browser trace or personal output."""
import json,os,sqlite3,time,urllib.request,uuid
from collections import defaultdict
from pathlib import Path

root=Path(__file__).resolve().parents[1]
runtime=root/'tmp/assistant-perf-isolated'
runtime.mkdir(parents=True,exist_ok=True)
health=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=5))
source_path=Path(health['database'])
with sqlite3.connect('file:'+source_path.as_posix()+'?mode=ro',uri=True) as original:
    copy=sqlite3.connect(runtime/'snapshot.db');original.backup(copy);copy.close()
with sqlite3.connect(runtime/'snapshot.db') as copy:
    values=copy.execute('select proof_json from recommendation_selection_proofs order by created_at desc').fetchall()
    proof=next(p for (raw,) in values if (p:=json.loads(raw)).get('raw','').lower()=='i am going shopping.')
owner=proof['catalog']['original']['owner_id'];wearer=proof['wearer_id']
os.environ['SMART_WARDROBE_DATABASE']=str(runtime/'snapshot.db')
os.environ['SMART_WARDROBE_DATA_DIR']=str(source_path.parent)
from fastapi.testclient import TestClient
from app.main import app
from app.infrastructure.security import issue_access_token
from app.application.recommendation import registered_recommendations_v12 as version
from app.development.mixed_wardrobe import gateway

times=defaultdict(list)
def wrap(name,fn):
 def measured(*args,**kwargs):
    start=time.monotonic()
    try:return fn(*args,**kwargs)
    finally:times[name+('_independent' if kwargs.get('independent') else '')].append(time.monotonic()-start)
 return measured
version.RegisteredStore.capture=wrap('capture',version.RegisteredStore.capture)
version.RegisteredStore.verify_record=wrap('verify_record',version.RegisteredStore.verify_record)
version.RegisteredStore.select_version=staticmethod(wrap('select',version.RegisteredStore.select_version))
version.RegisteredStore.recommend=wrap('recommend_total_including_nested_stages',version.RegisteredStore.recommend)
gateway.mirror=wrap('mirror_persistence',gateway.mirror)
gateway._record_from_verified=wrap('record_presentation_including_nested_stages',gateway._record_from_verified)
with TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000),headers={'Authorization':'Bearer '+issue_access_token(owner),'X-Wardrobe-Profile-Id':wearer}) as client:
 for request in ('I am going shopping.',):
    times.clear();started=time.monotonic()
    result=client.post('/api/v1/recommendations?pipeline=integrated',json={'submission_key':uuid.uuid4().hex,'wearer_profile_id':wearer,'request_text':request})
    body=result.json();print(repr(request),'http',result.status_code,'status',body.get('outcome',body.get('status')),'seconds',round(time.monotonic()-started,2),'stages',{k:[round(x,2) for x in v] for k,v in times.items()},flush=True)
 times.clear();started=time.monotonic()
 with version.RegisteredStore().connection() as conn:version.record_from_conn(conn,owner,proof['record_id'])
 print('historical_record_verify_seconds',round(time.monotonic()-started,2),'stages',{k:[round(x,2) for x in v] for k,v in times.items()},flush=True)
