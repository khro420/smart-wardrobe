from pathlib import Path
from copy import deepcopy
import json
from app.application.outfit_review import review_request_v125 as reader


def controls():
    rows=json.loads((Path(__file__).parent/'fixtures/reviewer_completion_manual.json').read_text(encoding='utf8'))['cases']
    for row in rows:row['request']=reader.replay_retained(row['request'])
    return rows


def extended_controls():
    from tests.test_reviewer_completion import replay,FRESH
    from tests.test_reviewer_comprehensive_feedback import fixture
    out=[]
    for id,case,source_id in [('DEV_LAYERS','explicit_layers','F34'),('DEV_DRESS','one_piece_dress','F01'),('DEV_SPORT','jersey_sports_shorts','F01'),('DEV_FORMAL','formal_shirt_trousers','F01'),('DEV_MIX','formal_shirt_sporty_shorts','F01'),('DEV_UNKNOWN','partially_unknown','F01')]:
        request=replay(next(r for r in FRESH if r['id']==source_id));f=deepcopy(fixture(case));out.append(dict(id=id,sources=request['sources'],request=request,garments=f['garments'],layers=f.get('layers',[]),evidence='Synthetic inventory with retained NLP; not a genuine wearer test'))
    return out
