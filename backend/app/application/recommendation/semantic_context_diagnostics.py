"""Opt-in private development evidence, never an ordinary API response/log."""
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
import json,logging,os


def record(raw,proposal=None,diagnostics=None,*,stage,outcome,reason=None):
    if os.getenv('SMART_WARDROBE_ASSISTANT_SEMANTIC_DIAGNOSTICS','false').casefold()!='true':return
    if os.getenv('SMART_WARDROBE_ENVIRONMENT','development')!='development':return
    from app.infrastructure.config import DATA_DIR
    root=Path(os.environ['LOCALAPPDATA'])/'SmartWardrobe/reviews/assistant_semantic_context_v1' if os.getenv('LOCALAPPDATA') else DATA_DIR/'private-diagnostics/assistant-semantic'
    resolution=(proposal or {}).get('analysis',{}).get('context_resolution') or diagnostics or {}
    value={'version':'assistant-private-semantic-diagnostic-1.0.0','timestamp':datetime.now(timezone.utc).isoformat(),
        'request':raw,'stage':stage,'validation_outcome':outcome,'reason':reason,
        'rule_context':resolution.get('rule_context','none' if resolution.get('fallback_invoked') else resolution.get('context')),
        'context_resolution':resolution,'model_identity':(proposal or {}).get('identity'),
        'mandatory_conditions':(proposal or {}).get('analysis',{}).get('hard'),
        'optional_preference':(proposal or {}).get('analysis',{}).get('optional'),
        'condition_availability':'captured' if proposal else 'proposal_not_completed; no executable recommendation',
        'not_published':True}
    try:
        root.mkdir(parents=True,exist_ok=True)
        with (root/(uuid4().hex+'.private.json')).open('x',encoding='utf8') as output:
            json.dump(value,output,ensure_ascii=False,allow_nan=False)
    except OSError:
        logging.getLogger('app.recommendation.failure').warning('Private semantic diagnostic storage unavailable; no request data logged')
