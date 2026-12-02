"""Pinned common occasion/role authority, additive to immutable previous bundles."""
from pathlib import Path
from functools import lru_cache
import hashlib,json
ID='context_22_v2'
HASH='c889d1117d0efc35fe35c388582d690154433405c15a2ac7b865628be0032738'
PATH=Path(__file__).parents[1]/'application/recommendation/config/shared_occasion_policy.v1.json'
@lru_cache(None)
def data():
 raw=PATH.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=HASH:raise ValueError('Shared occasion policy changed')
 value=json.loads(raw)
 from .occasion_resources import HASH as baseline
 if value['baseline_catalogue_sha256']!=baseline or len(value['contexts'])!=22:raise ValueError('Shared occasion baseline changed')
 return value

def bundle():
 from .context_bundle import ContextBundle
 data();return ContextBundle(ID,HASH,'S',(('shared_occasion_policy',HASH),))

def record():
 from .occasion_resources import record as previous
 base=previous()
 return {**base,'bundle_id':ID,'manifest_sha256':HASH,'grammar_sha256':HASH,'taxonomy_sha256':HASH,'policy_version':'context-relevance-policy-2.1.0','catalogue_version':'context-relevance-objectives-2.1.0','resources':{k:HASH for k in base['resources']}}
