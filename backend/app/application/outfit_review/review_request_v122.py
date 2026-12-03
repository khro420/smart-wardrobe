"""Versioned source-frame corrections over the same one-pass NLP assembler.

Frames cover complete, bounded speech acts, not arbitrary substring triggers.
Retained replay is labelled deterministic; it never invents a model prediction.
"""
from copy import deepcopy
import re
from hashlib import sha256
from pathlib import Path
from . import review_request_v121 as parent,review_request_consolidated as source,review_source

VERSION='outfit-review-request-1.2.2'
digest=source.digest
FLAGS=re.I
GOAL=r'(?:look|dress)(?:\s+a\s+little)?\s+(?:smarter|more\s+(?:polished|smart[- ]casual|formal))'
ADVICE=r'(?:what\s+(?:would|could)\s+you\s+(?:change|improve|adjust)(?:\s+about)?\s+(?:my|this|the)\s+outfit)'
SUIT=r'(?:(?:would|could|will)\s+(?:this|my|the)\s+outfit\s+(?:(?:be\s+)?(?:appropriate|suitable)|work))'
PROPERTY={
    'material':r'cotton|polyester|silk|wool|linen|leather|synthetic|fabric|material|composition',
    'measurement':r'measurements?|centimet(?:er|re)s?|inches|size',
    'fit':r'fit|tight|loose',
    'thickness':r'thick|thin|thickness',
    'comfort':r'comfort|comfortable',
    'weather':r'weather|waterproof|warm|rain',
    'performance':r'grip|performance|protection|injury',
}


def _match(pattern,text):return re.fullmatch(r'\s*'+pattern+r'\s*[?.!]?\s*',text,FLAGS)


def _span(s,a,b):return dict(field=s['field'],start=s['start']+a,end=s['start']+b,text=s['text'][a:b])


def _reference(s):
    """Exact existing taxonomy/descriptors for a bounded keep noun phrase.

    Used for retained sources with no saved token trace. Unknown modifiers fail
    closed. This does not supply a parse or change a mandatory predicate.
    """
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    raw=s['text'];clean=re.sub(r'^(?:my|the|this|these|our)\s+','',raw,flags=FLAGS)
    offset=len(raw)-len(clean)
    matches=[]
    for cat in review_source.CATEGORIES:
        pattern=r'(?<!\w)'+r'[- ]'.join(map(re.escape,cat.split('_')))+r'(?:s)?(?!\w)'
        for m in re.finditer(pattern,clean,FLAGS):matches.append((m,cat))
    if len(matches)!=1:return None
    m,cat=matches[0];before=clean[:m.start()];after=clean[m.end():]
    if after.strip():return None
    attrs=[];covered=set()
    for a,b,f,v in descriptor_matches(before):
        if f not in ('primary_colour','style','pattern'):return None
        attrs.append(dict(attribute=f,value=(v.replace(' ','_') if isinstance(v,str) else v),source=_span(s,offset+a,offset+b),text=before[a:b]));covered.update(range(a,b))
    if any(not c.isspace() and i not in covered for i,c in enumerate(before)):return None
    return dict(role=review_source.ROLES.get(cat,'unknown'),category=cat,plural=False,
        text=m.group(),source=_span(s,offset+m.start(),offset+m.end()),reference_attributes=attrs)


def _frame(s):
    raw=s['text'];text=raw.strip().rstrip('?.!').strip()
    if _match(r'(?:does|would|will|can)\s+(?:this|my|the)\s+outfit\s+(?:meet|satisfy)\s+(?:that|this|my|the)\s+requirements?',raw):return dict(kind='requirement_check')
    # Property identification is a question, never a mandatory cotton request.
    if re.match(r'^(?:is|are|can|could|what|how|does|do|will|would)\b',text,FLAGS) and not re.search(r'\b(?:must|need|require|prefer|want|without|unless|except|if)\b',text,FLAGS):
        for kind,words in PROPERTY.items():
            if re.search(r'\b(?:'+words+r')\b',text,FLAGS):
                if kind=='material' and re.search(r'\b(?:look|match|coordinate|good|beautiful|smarter|casual|formal)\b',text,FLAGS):continue
                # Preserve independent appearance/context clauses and fit-together.
                if kind=='fit' and re.search(r'\b(?:together|occasion|event)\b',text,FLAGS):continue
                if re.search(r'\b(?:and|but|also|then|together|coordinate|colours|colors|styles)\b',text,FLAGS):continue
                if not re.search(r'\b(?:shirt|t-shirt|jeans|shorts|trousers|jacket|outfit|clothes|garment|dress|it|this)\b',text,FLAGS):continue
                return dict(kind='unsupported_property',property=kind)
    if _match(ADVICE+r'\s*,?\s*if\s+anything',raw):return dict(kind='advice')
    if _match(r'if\s+you\s+(?:were|are)\s+(?:styling|reviewing)\s+(?:my|this|the)\s+outfit\s*,\s*what\s+would\s+you\s+(?:change|improve|adjust)',raw):return dict(kind='advice')
    # Hypothetical participant event, not an if-garment-then requirement.
    event=_match(SUIT+r'\s+(?:if|when)\s+(?:i|im|i\x27m)\s*(?:(?:am|were|was)\s+)?(?P<event>getting\s+interviewed|being\s+interviewed|attending\s+(?:(?:a|an|the)\s+)?(?:(?:job|research|media)\s+)?interview)',raw)
    if event:
        what=event['event'].lower()
        return dict(kind='event',context='professional.job_interview' if 'job' in what else 'review.interview',role='candidate')
    # Explicit passive roles are not silently assigned a job-interview context.
    if _match(r'(?:i\s+am|i\x27m|im)\s+(?:getting|being)\s+interviewed',raw):return dict(kind='event',context='review.interview',role='candidate')
    if _match(r'(?:is|would|could|will)\s+(?:this|my|the)\s+outfit\s+(?:be\s+)?(?:suitable|appropriate|work)\s+for\s+(?:a|my|the)\s+date',raw):return dict(kind='event',context='social.date',role='unspecified')
    aim=_match(r'how\s+can\s+i\s+'+GOAL+r'(?:\s+(?:(?:without\s+(?:changing|replacing))|(?:(?:while\s+)?(?:keeping|retaining)))\s+(?P<keep>.+?))?',raw)
    if aim:
        keep=None
        if aim['keep']:
            a,b=aim.span('keep');keep=_reference(_span(s,a,b))
            if keep is None:return None
        target=re.search(r'\b(?:smarter|more\s+(?:polished|smart[- ]casual|formal))\b',raw,FLAGS)
        return dict(kind='aim',style='formal' if target.group().lower()=='more formal' else 'smart_casual',target=_span(s,*target.span()),keep=keep)
    return None


def correct(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    result=deepcopy(value);result['version']=VERSION
    result['parent_interpretation_sha256']=value['identity_sha256']
    result['correction_sha256']=sha256(Path(__file__).read_bytes()).hexdigest()
    # The compound-category scanner retained the noun but skipped its adjacent
    # modifier (white T-shirt). Restore only existing exact descriptor spans.
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    for scope in result['comparison_scopes']:
        for ref in scope['selectors']:
            s=ref['source'];raw=result['sources'][s['field']]
            if '_' in (ref.get('category') or ''):
                for a,b,field,v in descriptor_matches(raw):
                    if b<=s['start'] and raw[b:s['start']].isspace() and not any(ch in raw[b:s['start']] for ch in ',;.?!'):
                        attr=dict(attribute=field,value=(v.replace(' ','_') if isinstance(v,str) else v),source=dict(field=s['field'],start=a,end=b,text=raw[a:b]),text=raw[a:b])
                        if attr not in ref['reference_attributes']:ref['reference_attributes'].append(attr)
            # Intensity is not silently discarded. Only the existing navy name
            # establishes a dark-blue relationship; other shade detail abstains.
            for attr in list(ref['reference_attributes']):
                if attr['attribute']!='primary_colour':continue
                a=attr['source']['start'];shade=re.search(r'\b(dark|light)\s+$',raw[:a],FLAGS)
                if shade:
                    ref['reference_attributes'].append(dict(attribute='reference_shade',value=shade[1].lower(),text=shade[1],source=dict(field=s['field'],start=shade.start(1),end=shade.end(1),text=raw[shade.start(1):shade.end(1)])))
    for component in result['components']:
        s=component['source'];frame=_frame(s)
        if frame is None:continue
        # Never remove a compiled clothing condition or independent evidence.
        if any(r['source']==s for r in result['clauses']):continue
        for key in ('intents','comparison_scopes','appearance_targets','occasions','unresolved','restrictions'):
            result[key]=[r for r in result[key] if r['source']!=s]
        result['semantic_evidence'].append(dict(source=deepcopy(s),prediction=None,source_witness=True,
            rule='bounded_review_speech_frame_v1',frame=deepcopy(frame),inference='deterministic_source_frame_not_model_prediction'))
        kind=frame['kind']
        if kind=='requirement_check':
            if result['clauses']:result['intents'].append(dict(source=deepcopy(s),kind='requirement_check',covered=True))
            else:result['unresolved'].append(dict(source=deepcopy(s),kind='requirement',reason='State the actual clothing requirement before asking whether it is met.'))
            continue
        if kind=='unsupported_property':
            result['unresolved'].append(dict(source=deepcopy(s),kind='unsupported_property',property=frame['property'],reason='Available confirmed appearance evidence does not establish '+frame['property']+'.'))
            continue
        kinds=['improvement'] if kind=='advice' else ['improvement','style_transformation'] if kind=='aim' else ['occasion_appearance']
        for k in kinds:result['intents'].append(dict(source=deepcopy(s),kind=k,covered=True))
        result['comparison_scopes'].append(dict(source=deepcopy(s),kind='whole_outfit',selectors=[],kinds=kinds))
        if kind=='event':
            event=dict(version='outfit-review-occasion-1.0.0',original_text=s['text'],context=frame['context'],role=frame['role'],dress_code=None,formality=None,grammar=VERSION,requirements=[],inferred_dress_code=False)
            if frame['context'].startswith('review.'):event['activity_class']='interview'
            event['interpretation_sha256']=digest(event)
            result['occasions'].append(dict(source=deepcopy(s),interpretation=event,source_event_terms=['interview' if frame['role']=='candidate' else 'date']))
        if kind=='aim':
            result['appearance_targets'].append(dict(style=frame['style'],value=frame['style'],direction='more',kind='style',mandatory=False,source=frame['target'],scope=dict(kind='whole_outfit',selectors=[])))
            if frame['keep']:result['restrictions'].append(dict(source=deepcopy(frame['keep']['source']),kind='keep_garment',selectors=[frame['keep']],reference_attributes=[],state='pending_inventory_binding'))
    # Do not duplicate consistency failures inherited from the original assembly.
    source._consistency(result)
    result['unresolved']=list({digest(r):r for r in result['unresolved']}.values())
    result['fully_interpreted']=not result['unresolved']
    result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return validate(result,result['sources'])


def interpret(goal,occasion,requirements,**controls):return correct(parent.interpret(goal,occasion,requirements,**controls))


def replay_retained(value):
    if value['version'] not in (source.VERSION,parent.VERSION,VERSION):raise ValueError('Unsupported retained request version')
    source.validate(value,value['sources'],expected_version=value['version'])
    return correct(value)


def validate(value,sources):return source.validate(value,sources,expected_version=VERSION)
