"""Original genuine interpretation replay; no new language model execution."""
from pathlib import Path
from copy import deepcopy
import json
from app.application.outfit_review import review_request_v122 as reader


def controls():
    rows=json.loads((Path(__file__).parent/'fixtures/reviewer_diverse_manual.json').read_text(encoding='utf8'))['cases']
    rows=deepcopy(rows)
    for row in rows:row['request']=reader.replay_retained(row['request'])
    return rows
