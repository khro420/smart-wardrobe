"""Profile one request against a private disposable copy of the verification database."""
import ast
import cProfile
import faulthandler
import os
from pathlib import Path
import sqlite3
import time
import uuid

root=Path(__file__).resolve().parents[1]
verification=root/'storage/final-verification'
runtime=root/'tmp/assistant-profile-run'
runtime.mkdir(parents=True,exist_ok=True)
source=sqlite3.connect(f'file:{(verification/"snapshot.db").as_posix()}?mode=ro',uri=True)
destination=sqlite3.connect(str(runtime/'isolated.db'))
source.backup(destination)
destination.close();source.close()
os.environ['SMART_WARDROBE_DATABASE']=str(runtime/'isolated.db')
os.environ['SMART_WARDROBE_DATA_DIR']=str(verification)
os.environ['PYTHONDONTWRITEBYTECODE']='1'
tree=ast.parse((verification/'fix-check.py').read_text(encoding='utf-8-sig'))
login=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='post' and n.args and isinstance(n.args[0],ast.Constant) and n.args[0].value=='/api/v1/account/login')
credentials=ast.literal_eval(next(k.value for k in login.keywords if k.arg=='json'))
from fastapi.testclient import TestClient
from app.main import app
with (runtime/'stacks.log').open('w',encoding='utf-8') as stack:
    faulthandler.dump_traceback_later(20,repeat=True,file=stack)
    with TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000)) as c:
        r=c.post('/api/v1/account/login',json=credentials);r.raise_for_status()
        c.headers['Authorization']='Bearer '+r.json()['access_token']
        profiles=c.get('/api/v1/account/wardrobe-profiles').json()
        p=next(p for p in profiles if p['name']=='Male')
        c.headers['X-Wardrobe-Profile-Id']=p['id']
        profile=cProfile.Profile();start=time.monotonic();profile.enable()
        response=c.post('/api/v1/recommendations?pipeline=integrated',json={'submission_key':uuid.uuid4().hex,'wearer_profile_id':p['id'],'request_text':"I'm going shopping."})
        profile.disable();profile.dump_stats(str(runtime/'profile.pstats'))
        print('status',response.status_code,'outcome',response.json().get('status'),'seconds',round(time.monotonic()-start,2),flush=True)
    faulthandler.cancel_dump_traceback_later()
