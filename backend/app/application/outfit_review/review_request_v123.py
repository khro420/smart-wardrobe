"""Colour relationship/source frames over the unchanged consolidated NLP path."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
from . import review_request_v122 as parent,review_request_consolidated as source,review_source,review_colour

VERSION='outfit-review-request-1.2.3'
digest=parent.digest
I=re.I
AXIS=r'colou?rs?|colou?r\s+(?:combination|palette|scheme)'
REF=r'(?:the|this|these|those|my|our)'
RELATIONS=r'contrasting|similar|bright|balanced|colourful|colorful'


def frame(s):
    raw=s['text']
    # Whole-clause source grammar. Extra conditions/modifiers cannot disappear.
    q=re.fullmatch(r'\s*(?:(?:are|do|does|is|would|could)\s+)?(?:'+REF+r'\s+)?(?P<axis>'+AXIS+r')(?:(?:\s+of\s+(?:my|this|the)\s+outfit))?\s+(?:(?:look|seem|appear|be)\s+)?(?P<relation>(?:(?:too|very)\s+)?(?:'+RELATIONS+r')(?:\s+together)?|clash|(?:work|go)(?:\s+well)?\s+together|match)\s*\??\s*',raw,I)
    if q:
        relation=q['relation'].lower();kind='brightness' if 'bright' in relation else 'similarity' if 'similar' in relation else 'balance' if 'balanced' in relation else 'amount' if 'colourful' in relation or 'colorful' in relation else 'contrast' if 'contrast' in relation or 'clash' in relation else 'coordination'
        return dict(kind='colour_question',relationship=kind)
    if re.fullmatch(r'\s*is\s+there\s+too\s+much\s+colou?r(?:\s+(?:in\s+)?(?:my|this|the)\s+outfit)?\s*\??\s*',raw,I):return dict(kind='colour_question',relationship='amount')
    preference=re.fullmatch(r'\s*(?:i\s+(?:(?:would\s+)?prefer|want|would\s+like)|i\x27d\s+(?:prefer|like))\s+(?:a\s+)?(?P<direction>darker|lighter|brighter|more\s+muted|less\s+colou?rful|more\s+neutral)\s+(?P<axis>colou?rs?|appearance)(?:\s+for\s+(?P<member>.+?))?\s*[.!?]?\s*',raw,I)
    if preference:
        member=None
        if preference['member']:
            a,b=preference.span('member');member=parent._reference(parent._span(s,a,b))
            if member is None:return None
        return dict(kind='colour_preference',direction=preference['direction'].lower(),member=member,source=parent._span(s,*preference.span('direction')))
    improvement=re.fullmatch(r'\s*how\s+can\s+i\s+improve\s+(?:the|my)\s+(?:'+AXIS+r')(?:\s+of\s+(?:my|this|the)\s+outfit)?(?:\s+(?:(?:without\s+(?:changing|replacing))|(?:(?:while\s+)?(?:keeping|retaining)))\s+(?P<keep>.+?))?\s*\??\s*',raw,I)
    if improvement:
        keep=None
        if improvement['keep']:
            keep=parent._reference(parent._span(s,*improvement.span('keep')))
            if keep is None:return None
        return dict(kind='colour_improvement',keep=keep)
    return None


def correct(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    result=deepcopy(value);result['version']=VERSION
    result['parent_colour_interpretation_sha256']=value['identity_sha256']
    result['colour_source_correction_sha256']=sha256(Path(__file__).read_bytes()).hexdigest()
    for component in result['components']:
        s=component['source'];f=frame(s)
        if f is None or any(c['source']==s for c in result['clauses']):continue
        for key in ('intents','comparison_scopes','appearance_targets','unresolved','restrictions'):
            result[key]=[r for r in result[key] if r['source']!=s]
        kinds=['colour_coordination']+(['coordination_improvement'] if f['kind']=='colour_improvement' else ['colour_preference'] if f['kind']=='colour_preference' else [])
        result['intents'].extend(dict(kind=k,covered=True,source=deepcopy(s),**({'relationship':f['relationship']} if 'relationship' in f else {})) for k in kinds)
        result['comparison_scopes'].append(dict(source=deepcopy(s),kind='whole_outfit',selectors=[],kinds=kinds))
        if f['kind']=='colour_preference':
            member=f['member'];result['appearance_targets'].append(dict(style=None,kind='colour',value=f['direction'],direction='relative',mandatory=False,preference=True,source=f['source'],scope=dict(kind='members' if member else 'whole_outfit',selectors=[member] if member else [])))
        if f.get('keep'):result['restrictions'].append(dict(kind='keep_garment',source=deepcopy(f['keep']['source']),selectors=[f['keep']],reference_attributes=[],state='pending_inventory_binding'))
        result['semantic_evidence'].append(dict(source=deepcopy(s),prediction=None,source_witness=True,rule='bounded_colour_source_frame_v1',frame=f,inference='deterministic_source_frame_not_model_prediction'))
    # Bind existing selectable exact labels even when the closed NLP descriptor
    # ontology lacks them. This affects descriptive references only, not clauses.
    for scope in result['comparison_scopes']:
        for member in scope['selectors']:
            s=member['source'];raw=result['sources'][s['field']];prefix=raw[:s['start']]
            match=re.search(r'\b('+'|'.join(sorted(review_colour.COLOURS,key=len,reverse=True))+r')\s+$',prefix,I)
            if not match:continue
            attr=dict(attribute='primary_colour',value=match[1].lower(),text=match[1],source=dict(field=s['field'],start=match.start(1),end=match.end(1),text=raw[match.start(1):match.end(1)]))
            if not any(a['attribute']==attr['attribute'] and a['value']==attr['value'] for a in member['reference_attributes']):member['reference_attributes'].append(attr)
    from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS
    extra_names=set(review_colour.COLOURS)-set(CANONICAL_ENUMS['primary_colour'])
    for row in result['unresolved']:
        if row['kind']!='requirement':continue
        names=sorted(set(re.findall(r'\b(?:'+'|'.join(extra_names)+r')\b',row['source']['text'],re.I)))
        if names:
            row.update(kind='unsupported_colour_condition',colour_names=names,reason='The exact named colour condition is outside the current typed requirement vocabulary; its strength and full source are retained, not replaced by a broader family.')
    result['fully_interpreted']=not result['unresolved'];result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return validate(result,result['sources'])


def interpret(goal,occasion,requirements,**controls):return correct(parent.interpret(goal,occasion,requirements,**controls))


def replay_retained(value):
    if value['version'] not in (source.VERSION,'outfit-review-request-1.2.1',parent.VERSION,VERSION):raise ValueError('Unsupported retained request version')
    source.validate(value,value['sources'],expected_version=value['version'])
    return correct(parent.replay_retained(value) if value['version'] not in (parent.VERSION,VERSION) else value)


def validate(value,sources):return source.validate(value,sources,expected_version=VERSION)
