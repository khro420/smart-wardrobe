"""Exact saved requests replayed through versioned deterministic rebind only."""
from pathlib import Path
from copy import deepcopy
import json
from app.application.outfit_review import review_request_v121 as reader

def controls():
    rows=json.loads((Path(__file__).parent/'fixtures/reviewer_practical_manual.json').read_text(encoding='utf8'))['cases']
    rows=deepcopy(rows)
    for r in rows:r['request']=reader.replay_retained(r['request'])
    return rows
