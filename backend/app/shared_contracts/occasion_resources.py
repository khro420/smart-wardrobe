"""Pinned additive resource metadata; no application/service dependency."""
from pathlib import Path
import hashlib,json
from functools import lru_cache
ID='context_22_v1'
PATH=Path(__file__).parents[1]/'application/recommendation/config/occasion_catalogue.v1.json'
HASH='9714c914a481b273fbb4ca2f904a15f15f7c23e66e44d2fe22cbb622647858f1'

@lru_cache(None)
def data():
    raw=PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASH:raise ValueError('Changed occasion catalogue')
    value=json.loads(raw)
    from app.shared_contracts.context_bundle import ContextBundle
    if value['baseline_bundle_sha256']!=ContextBundle.load('context_18_v1').manifest_sha256:raise ValueError('Changed baseline context bundle')
    if len(value['new_contexts'])!=4 or len(value['model_hypotheses'])!=22:raise ValueError('Invalid occasion catalogue size')
    return value

def bundle():
    from app.shared_contracts.context_bundle import ContextBundle
    data();return ContextBundle(ID,HASH,'O',(('occasion_catalogue',HASH),))

def record():
    from app.shared_contracts.context_bundle import ContextBundle
    base=ContextBundle.load('context_18_v1').record
    return {**base,'manifest_sha256':HASH,'grammar_sha256':HASH,'taxonomy_sha256':HASH,
        'resources':{'application/recommendation/config/context_relevance_policy.v2.json':HASH,'application/recommendation/config/context_relevance_objectives.v2.json':HASH},
        'policy_version':'context-relevance-policy-2.0.0','catalogue_version':'context-relevance-objectives-2.0.0',
        'targets':{**base['targets'],**{e['id']:e['target'] for e in data()['new_contexts']}},
        'bundle_id':ID, 'scopes':{**base['scopes'],**{e['id']:dict(binding='appearance.'+e['id'],target=e['id'],negative_parent=e['id'],venues=['hotel','office','restaurant','university','campus','library','cinema','cafe','city','company'],companions=['friends','classmates','colleagues','family'],activity=e['activity']) for e in data()['new_contexts']}}}
