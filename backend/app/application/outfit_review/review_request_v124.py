"""Versioned pattern/complexity frames; same consolidated NLP and typed compiler."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
from . import review_request_v123 as parent,review_request_consolidated as source,review_reference
from .contract import PATTERNS

VERSION='outfit-review-request-1.2.4'
digest=parent.digest
AXIS=r'(?:patterns?|prints?)(?:\s+(?:combination|mix))?'


def frame(s):
    raw=s['text'];I=re.I
    q=re.fullmatch(r'\s*(?:do|does|would|could|are)\s+(?:(?:the|these|my|our)\s+)?(?P<axis>(?:colou?rs?\s+and\s+)?'+AXIS+r')(?:\s+of\s+(?:my|this|the)\s+outfit)?\s+(?:(?:work|go)(?:\s+well)?\s+together|match|clash|too\s+many)\s*\??\s*',raw,I)
    if q:return dict(kind='pattern_question',colour='colour' in q['axis'].lower() or 'color' in q['axis'].lower())
    if re.fullmatch(r'\s*are\s+there\s+too\s+many\s+(?:patterns|prints)\s*\??\s*',raw,I):return dict(kind='pattern_question',colour=False)
    kinds=r'(?:stripes?|striped|checks?|checked|plain|floral|graphic|patterned)'
    q=re.fullmatch(r'\s*do\s+(?P<first>'+kinds+r')\s+and\s+(?P<second>'+kinds+r')\s+(?:work|go)(?:\s+well)?\s+together\s*\??\s*',raw,I)
    if q:
        aliases={'stripes':'striped','stripe':'striped','checks':'checked','check':'checked'}
        return dict(kind='pattern_question',colour=False,pattern_types=[aliases.get(q[k].lower(),q[k].lower()) for k in ('first','second')])
    if re.fullmatch(r'\s*(?:does|would|could)\s+(?:my|this|the)\s+outfit\s+(?:look|seem|appear)\s+(?:too\s+)?busy\s*\??\s*',raw,I):return dict(kind='complexity_question',colour=True)
    improvement=re.fullmatch(r'\s*how\s+can\s+i\s+(?:(?:make\s+(?:my|this|the)\s+outfit\s+(?:look\s+)?(?P<less>less\s+busy))|(?:(?:improve|simplify)\s+(?:the|my)\s+(?:'+AXIS+r')(?:\s+of\s+(?:my|this|the)\s+outfit)?))(?:\s+(?:(?:without\s+(?:changing|replacing))|(?:(?:while\s+)?(?:keeping|retaining)))\s+(?P<keep>.+?))?\s*\??\s*',raw,I)
    if improvement:
        keep=parent.parent._reference(parent.parent._span(s,*improvement.span('keep'))) if improvement['keep'] else None
        if improvement['keep'] and keep is None:return None
        return dict(kind='pattern_improvement',colour=bool(improvement['less']),keep=keep)
    return None


def correct(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    result=deepcopy(value);result['version']=VERSION;result['parent_pattern_interpretation_sha256']=value['identity_sha256'];result['pattern_source_correction_sha256']=sha256(Path(__file__).read_bytes()).hexdigest()
    for c in result['components']:
        s=c['source'];f=frame(s)
        if not f or any(r['source']==s for r in result['clauses']):continue
        for key in ('intents','comparison_scopes','appearance_targets','unresolved','restrictions'):result[key]=[r for r in result[key] if r['source']!=s]
        kinds=['pattern_relationship']+(['colour_coordination'] if f['colour'] else [])+(['pattern_improvement'] if f['kind']=='pattern_improvement' else [])+(['visual_complexity'] if f['kind']=='complexity_question' or f['kind']=='pattern_improvement' and f['colour'] else [])
        result['intents'].extend(dict(kind=k,covered=True,source=deepcopy(s),**({'pattern_types':f['pattern_types']} if f.get('pattern_types') else {})) for k in kinds)
        result['comparison_scopes'].append(dict(source=deepcopy(s),kind='whole_outfit',selectors=[],kinds=kinds))
        if f.get('keep'):result['restrictions'].append(dict(source=deepcopy(f['keep']['source']),kind='keep_garment',selectors=[f['keep']],reference_attributes=[],state='pending_inventory_binding'))
        result['semantic_evidence'].append(dict(source=deepcopy(s),prediction=None,source_witness=True,rule='bounded_pattern_source_frame_v1',frame=f,inference='deterministic_source_frame_not_model_prediction'))
    # Preserve source modifiers on compound nouns and existing UI pattern words
    # absent from the closed production descriptor vocabulary. No reparse.
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    for scope in result['comparison_scopes']:
        for member in scope['selectors']:
            s=member['source'];raw=result['sources'][s['field']];marks=list(re.finditer(r'\b(?:my|our|the|this|these)\s+',raw[:s['start']],re.I))
            if not marks:continue
            a,b=marks[-1].end(),s['start'];modifier=raw[a:b]
            if not re.fullmatch(r'[\w -]*',modifier) or any(re.search(r'\b'+re.escape(c.replace('_',' '))+r'\b',modifier,re.I) for c in source.src.CATEGORIES):continue
            covered=set();attrs=[]
            for x,y,f,v in descriptor_matches(raw):
                if a<=x<y<=b:attrs.append((x,y,f,(v.replace(' ','_') if isinstance(v,str) else v)));covered.update(range(x,y))
            for match in re.finditer(r'\b('+'|'.join(PATTERNS)+r')\b',raw[a:b],re.I):
                x,y=a+match.start(),a+match.end();attrs.append((x,y,'pattern',match[1].lower()));covered.update(range(x,y))
            for x,y,f,v in attrs:
                attr=dict(attribute=f,value=v,text=raw[x:y],source=dict(field=s['field'],start=x,end=y,text=raw[x:y]))
                if not any(t['attribute']==f and review_reference.normalize(f,t['value'])==review_reference.normalize(f,v) for t in member['reference_attributes']):member['reference_attributes'].append(attr)
            if any(not ch.isspace() and ch!='-' and i not in covered for i,ch in enumerate(raw) if a<=i<b):
                member['reference_attributes'].append(dict(attribute='unresolved_modifier',value=raw[a:b].strip(),text=raw[a:b],source=dict(field=s['field'],start=a,end=b,text=raw[a:b])))
    for row in result['unresolved']:
        names=re.findall(r'\b(graphic|patterned)\b',row['source']['text'],re.I)
        if row['kind']=='requirement' and names:row.update(kind='unsupported_pattern_condition',pattern_names=names,reason='This existing UI pattern label has no exact typed requirement equivalent; the full condition and its strength are retained.')
    result['fully_interpreted']=not result['unresolved'];result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return validate(result,result['sources'])


def interpret(goal,occasion,requirements,**controls):return correct(parent.interpret(goal,occasion,requirements,**controls))


def replay_retained(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    return correct(parent.replay_retained(value))


def validate(value,sources):return source.validate(value,sources,expected_version=VERSION)
