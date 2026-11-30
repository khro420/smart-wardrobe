"""Stabilized reviewer entry: same parse/NLI pipeline, exact reviewer UI domains."""
from copy import deepcopy
import re
from . import review_request_v124 as parent,review_request_consolidated as source,review_conditions

VERSION='outfit-review-request-1.2.5'
digest=parent.digest


def correct(value,documents=None):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    result=deepcopy(value);result['version']=VERSION;result['parent_stabilization_sha256']=value['identity_sha256']
    for c in result['components']:
        s=c['source'];raw=s['text']
        # General source frames have no event/requirement authority. They cannot
        # absorb a conditional modifier, another actor or an external action.
        complexity=re.fullmatch(r'\s*(?:does|would|could)\s+(?:this|my|the)\s+(?:outfit|combination)\s+(?:look|seem|appear)\s+(?:too\s+|excessively\s+)?busy\s*\??\s*',raw,re.I)
        simplify=re.fullmatch(r'\s*how\s+(?:can|could)\s+i\s+(?:improve|simplify)\s+(?:the|my)\s+(?:patterns?|prints?)(?:\s+(?:mix|combination))?(?:\s+(?:in|of)\s+(?:my|this|the)\s+outfit)?\s*\??\s*',raw,re.I)
        similarity=re.fullmatch(r'\s*are\s+(?:the|these|my)\s+(?:(?:blue|green|red|grey|navy|brown)\s+)?(?:tones|shades)\s+too\s+similar\s+in\s+(?:this|my|the)\s+(?:outfit|combination)\s*\??\s*',raw,re.I)
        full_pattern=parent.frame(s)
        if complexity or simplify or similarity or full_pattern:
            # Remove only findings inside a wholly accounted source frame.
            if not any(r['source']['field']==s['field'] and s['start']<=r['source']['start'] and r['source']['end']<=s['end'] for r in result['clauses']):
                result['unresolved']=[r for r in result['unresolved'] if not(r['source']['field']==s['field'] and s['start']<=r['source']['start'] and r['source']['end']<=s['end'] and r['kind']=='appearance_scope')]
            kinds=['colour_coordination'] if similarity else ['pattern_relationship','pattern_improvement'] if simplify else ['pattern_relationship','colour_coordination','visual_complexity'] if complexity else []
            for k in kinds:
                if not any(i['kind']==k and i['source']==s for i in result['intents']):result['intents'].append(dict(kind=k,covered=True,source=deepcopy(s),**({'relationship':'similarity'} if similarity else {})))
        if documents and s['field'] in documents:
            tokens=[t for t in documents[s['field']] if s['start']<=t.idx<s['end']]
            # A plain modifier attached to a garment does not turn a general
            # garment comparison into a pattern-only request.
            named_axis=any(t.lemma_ in ('pattern','print','colour','color','style') and t.pos_=='NOUN' for t in tokens)
            selectors=[r for scope in result['comparison_scopes'] if scope['source']==s for r in scope['selectors']]
            layer_focus=any(i['source']==s and i['kind']=='layering_relationship' for i in result['intents'])
            if len(selectors)>=2 and not named_axis and not layer_focus and any(t.lemma_ in ('match','work','go') for t in tokens):
                if not any(i['kind']=='general_appearance' and i['source']==s for i in result['intents']):result['intents'].append(dict(kind='general_appearance',covered=True,source=deepcopy(s)))
                for scope in result['comparison_scopes']:
                    if scope['source']==s:scope['kinds']=sorted(set(scope['kinds'])|{'general_appearance'})
    result['fully_interpreted']=not result['unresolved']
    result['identity_sha256']=digest({k:v for k,v in result.items() if k!='identity_sha256'})
    return validate(result,result['sources'])


def interpret(goal,occasion,requirements,**controls):
    documents={};parse=controls.pop('parser',source.language.parse)
    if 'occasion_reader' not in controls:
        from .activity_occasion import interpret_for_review
        controls['occasion_reader']=lambda text:interpret_for_review(text,reviewer_query=True).model_dump(mode='json')
    def capture(text):
        doc=parse(text);documents[text]=doc
        return doc
    value=parent.interpret(goal,occasion,requirements,parser=capture,condition_compiler=controls.pop('condition_compiler',review_conditions.compile),**controls)
    by_field={f:documents[t] for f,t in value['sources'].items() if t in documents}
    return correct(value,by_field)


def replay_retained(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    return correct(parent.replay_retained(value))


def validate(value,sources):
    source.validate(value,sources,expected_version=VERSION)
    for c in value['clauses']:
        d=c['document']
        if d['grammar_version']==review_conditions.VERSION:
            review_conditions.validate(d)
            if d['revision']!=digest(dict(source=c['source']['text'],document={k:v for k,v in d.items() if k!='revision'})):raise ValueError('Reviewer condition source identity changed')
    return value
