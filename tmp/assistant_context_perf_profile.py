"""Aggregate CPU profile of a saved proof, read-only and without request traces."""
import cProfile
import hashlib
import io
import json
import pstats
import sqlite3
import time
import urllib.request
from pathlib import Path

health=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=5))
path=health['database'].replace('\\','/')
with sqlite3.connect('file:'+path+'?mode=ro',uri=True) as conn:
    rows=conn.execute('select proof_json from recommendation_selection_proofs order by created_at desc').fetchall()
    proof=next(p for (raw,) in rows if (p:=json.loads(raw)).get('raw','').lower()=='i am going shopping.' and hashlib.sha256(json.dumps(p['decision'],sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()=='e6206601f4bd3e4830c6f2bef34000063a7ebb9b8f33e23cb8314b19f9b60c23')
from app.application.recommendation import registered_recommendations as registered
from app.development.mixed_wardrobe.core import encoded
reader=registered._reader(proof['version'])
options=dict(independent=True,seen=reader.RegisteredStore.seen(proof['seen']),floor=proof['floor'],
             _personalization=proof['personalization'],_semantic_proposal=proof['semantic_proposal'])
print('Frozen proof: source_count',len(proof['catalog']['original']['source_table']['entries']),
      'expected_candidates',proof['decision']['mandatory']['examined'],flush=True)
start=time.monotonic();profiler=cProfile.Profile();profiler.enable()
result=reader.RegisteredStore.select_version(proof['version'],proof['catalog'],proof['raw'],proof['wearer_id'],**options)
profiler.disable()
print('seconds',round(time.monotonic()-start,2),'exact_decision_match',result==proof['decision'],
      'decision_sha256',hashlib.sha256(encoded(result)).hexdigest(),flush=True)
out=io.StringIO();pstats.Stats(profiler,stream=out).strip_dirs().sort_stats('cumulative').print_stats(40)
print(out.getvalue(),flush=True)
