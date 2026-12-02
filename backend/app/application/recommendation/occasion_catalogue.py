"""Pinned additive consumer catalogue; existing bundles remain immutable."""
from pathlib import Path
from dataclasses import replace
import hashlib,json
from functools import lru_cache

from app.shared_contracts.occasion_resources import ID,HASH,PATH,data,bundle,record

def registry():
    from .context_policy_registry import ContextPolicyRegistry,Binding,Predicate,SAVED_CONTRACT
    from app.domain.value_objects.general_context_request import Situation
    base=ContextPolicyRegistry.load(bundle_id='context_18_v1');situations=[s for s in base.situations if s.identifier in {b.situation for b in base.bindings}];bindings=list(base.bindings)
    for e in data()['new_contexts']:
        situations.append(Situation(e['id'],e['label'],tuple(e['phrases']),e['activity'],None,e['id']))
        note='No dress code was supplied. This appearance suggestion uses recorded '+e['target']+' style; it does not verify physical suitability or event compliance.'
        bindings.append(Binding('appearance.'+e['id'],e['id'],e['id'],('unspecified',),None,('situation',),SAVED_CONTRACT,
            (Predicate('appearance-recorded-style',None,'saved_style_in',tuple(e['allowed_styles'])),),'missing_recorded_style','unsupported_explicit_code',
            'occasion-appearance-1.0.0','ordinary_parent_negative_v1',('hotel','office','restaurant','university','campus','library','cinema','cafe','city','company'),('friends','classmates','colleagues','family'),note,e['limits'],e['id']))
    return replace(base,version='context-registry-3.0.0',hash=HASH,taxonomy_hash=HASH,situations=tuple(situations),bindings=tuple(bindings),bundle_id=ID)

def policy():
    from .context_relevance_policy import ContextRelevancePolicy,ObjectiveEntry
    from app.domain.value_objects.context_relevance import RelativeObjective
    base=ContextRelevancePolicy.load(bundle_id='context_18_v1');entries=list(base.entries)
    for e in data()['new_contexts']:
        objective=RelativeObjective('prototype.'+e['id'],e['id'],e['target'],'prototype_convention',
            'Ranking recorded '+e['target']+' appearance for '+e['label'].lower()+'.',e['limits'])
        entries.append(ObjectiveEntry(objective,'appearance.'+e['id'],('hotel','office','restaurant','university','campus','library','cinema','cafe','city','company'),('friends','classmates','colleagues','family')))
    return replace(base,policy_sha256=HASH,catalogue_sha256=HASH,grammar_sha256=HASH,registry=registry(),entries=tuple(entries),bundle_id=ID,
        policy_version='context-relevance-policy-2.0.0',catalogue_version='context-relevance-objectives-2.0.0')

def nlp_resources():
    from app.development.mixed_wardrobe.semantic_typed_source import resources
    parser,_,rules=resources();return parser,registry(),rules
