"""Eight retained genuine requests; keep-trousers is a synthetic control only."""
import json
from copy import deepcopy
from pathlib import Path
from app.application.outfit_review import review_request_v123 as reader


def controls():
    rows=json.loads((Path(__file__).parent/'fixtures/reviewer_colour_manual.json').read_text(encoding='utf8'))['cases']
    for row in rows:row['request']=reader.replay_retained(row['request'])
    return rows


def development_keep_control():
    row=deepcopy(controls()[2]);raw='How can I improve the colours without changing my trousers?';s=dict(field='goal',start=0,end=len(raw),text=raw)
    q=row['request'];q.update(version=reader.parent.VERSION,sources=dict(goal=raw,occasion='',requirements=''),intents=[],clauses=[],occasions=[],appearance_targets=[],comparison_scopes=[],restrictions=[],components=[dict(source=s,speech_act='SYNTHETIC_DEVELOPMENT_CONTROL')],semantic_evidence=[],unresolved=[dict(source=s,kind='requirement',reason='Explicit source-only development control, not a model prediction')],fully_interpreted=False)
    q['identity_sha256']=reader.digest({k:v for k,v in q.items() if k!='identity_sha256'});row.update(id='DEV_KEEP',sources=q['sources'],request=reader.replay_retained(q),evidence='Synthetic source control; never manually submitted')
    return row
