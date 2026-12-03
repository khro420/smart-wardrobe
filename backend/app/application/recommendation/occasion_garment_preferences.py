"""Shared source-grounded recreational defaults; never garment admission rules."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json

RESOURCE=Path(__file__).with_name('config')/'occasion_garment_preferences.v1.json'
HASH='e48fbcb39d3b118d3f6a56614f3ad0f1cd6859acfad11cbd2a080a4858465281'
VERSION='occasion-garment-preferences-1.0.0'


def policy():
    raw=RESOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASH:raise ValueError('Changed occasion category policy')
    return json.loads(raw)


def activity(raw,doc,context,*,excluded=(),span=None,normalization=None,reviewer=False):
    """Called only after the existing complete context/ownership validation.

    NLI supplies no subtype. Only activity tokens outside clothing clauses are
    retained. Multiple different named activities disable a specific default.
    """
    if context!=policy()['canonical_context']:return None
    from app.development.mixed_wardrobe.semantic_context_scope import context_actor
    from app.development.mixed_wardrobe.semantic_requested_actions import negative
    rules=policy();found={};general={}
    for t in doc:
        a,b=t.idx,t.idx+len(t)
        if span and not span[0]<=a<b<=span[1] or any(x<=a<b<=y for x,y in excluded):continue
        if any(negative(p) for p in (t,*t.ancestors)):continue
        if not reviewer and context_actor(t) is False:continue
        key=next((k for k,words in rules['activities'].items() if t.lemma_.lower() in words),None)
        if key=='running' and any(c.dep_ in ('dobj','obj') for c in t.children):continue
        broad=next((k for k,words in rules['general_activity_lemmas'].items() if t.lemma_.lower() in words),None)
        if t.lemma_=='weight' and any(p.lemma_=='lift' for p in (t,*t.ancestors)):broad='weightlifting'
        if not key and not broad:continue
        if normalization:
            from app.application.nlp.natural_input_v1 import original_span
            source=original_span(normalization,a,b)
        else:source=dict(start=a,end=b,text=raw[a:b])
        (found if key else general).setdefault(key or broad,[]).append(source)
    subtype=next(iter(found)) if len(found)==1 else next(iter(general)) if not found and len(general)==1 else 'general_exercise'
    return dict(version=VERSION,policy_sha256=HASH,context=context,subtype=subtype,
        provenance='explicit_source_activity' if len(found)==1 or not found and len(general)==1 else 'general_context_only',
        sources=[s for values in (*found.values(),*general.values()) for s in values],
        ambiguous_subtypes=sorted(found) if len(found)>1 else [],
        default_available=len(found)==1 and subtype in rules['preferences'],mandatory=False)


def suppressed(groups,optional=False):
    if optional:return dict(upper='explicit_optional_preference',lower='explicit_optional_preference')
    result={}
    for group in groups:
        if not any(p['attribute'] in ('category','sleeve_length') for p in group.get('conditions',group.get('predicates',[]))):continue
        role=group['role']
        for r in ('upper','lower') if role in ('all_selected','all_reviewed','base') else ('upper',) if role=='base_upper_body' else (role,):
            if r in ('upper','lower'):result[r]='explicit_category_or_sleeve_condition'
    return result


def defaults(activity_context,disabled):
    if not activity_context or activity_context['policy_sha256']!=HASH or not activity_context['default_available']:return {}
    return {r:p for r,p in policy()['preferences'][activity_context['subtype']].items() if r not in disabled}


def match(category,sleeve,predicates):
    """Values must already be independently qualified; None is not a match."""
    if category is None:return None
    if category in predicates.get('category',[]):return True
    if sleeve is not None and set(sleeve)&set(predicates.get('sleeve_length',[])):return True
    return None if category is None or predicates.get('sleeve_length') and sleeve is None else False


def relevance(style,observations):
    if not observations:return style
    category=F(sum(row['matched'] is True for row in observations),len(observations))
    rules=policy();return F(rules['style_weight'])*style+F(rules['category_weight'])*category
