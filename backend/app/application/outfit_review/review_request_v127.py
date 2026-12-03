"""Conversational source roles over the existing single-parse reviewer."""
from copy import deepcopy
from . import review_request_v126 as parent,review_conversation as conversation,review_request_consolidated as assembler
VERSION='outfit-review-request-1.2.7'
digest=parent.digest


def scenario(raw,tokens,field):
    return parent.occasion_scope(raw,tokens,field,query_witness=lambda q:any(t.lower_=='too' for t in q) and any(t.lemma_ in ('casual','formal','dress') for t in q))


def correct(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    parent.validate(value,value['sources']);v=deepcopy(value);v['version']=VERSION;v['parent_conversation_sha256']=value['identity_sha256']
    for component in v['components']:
        meaning=component.get('meaning',{});s=component['source'];preserve=meaning.get('preserve')
        if preserve and preserve['kind']=='garments':
            row=dict(source=deepcopy(preserve['source']),kind='keep_garment',selectors=deepcopy(preserve['selectors']),reference_attributes=[],state='pending_inventory_binding')
            if row not in v['restrictions']:v['restrictions'].append(row)
        if any(t.get('kind')=='pattern' and t['direction']=='less' for t in meaning.get('targets',[])):
            for kind in ('pattern_relationship','pattern_improvement','visual_complexity'):
                if not any(i['kind']==kind and i['source']==s for i in v['intents']):v['intents'].append(dict(kind=kind,covered=True,source=deepcopy(s)))
        if meaning.get('assessment_only'):
            excluded={'improvement','coordination_improvement','style_transformation'}
            v['intents']=[i for i in v['intents'] if i['source']!=s or i['kind'] not in excluded]
            for scope in v['comparison_scopes']:
                if scope['source']==s:scope['kinds']=[k for k in scope['kinds'] if k not in excluded]
        if meaning.get('kind')=='colour_link':
            v['intents']=[i for i in v['intents'] if i['source']!=s or i['kind'] not in ('general_appearance','pattern_relationship','style_relationship')]
            for scope in v['comparison_scopes']:
                if scope['source']==s:scope['kinds']=[k for k in scope['kinds'] if k not in ('general_appearance','pattern_relationship','style_relationship')]
        if meaning.get('whole_comparison'):
            for scope in v['comparison_scopes']:
                if scope['source']==s:scope.update(kind='whole_outfit',selectors=[])
        # Conversation plans do not transform an annotation/permission into an
        # appearance request via later historical presentation frames.
        if component['speech_act']=='annotation':
            for key in ('intents','comparison_scopes','unresolved'):
                v[key]=[r for r in v[key] if r['source']!=s]
    v['unresolved']=list({digest(r):r for r in v['unresolved']}.values());v['fully_interpreted']=not v['unresolved'];v['identity_sha256']=digest({k:x for k,x in v.items() if k!='identity_sha256'})
    return validate(v,v['sources'])


def interpret(goal,occasion,requirements,**controls):
    # Parent keeps the same models, compiler, source identities and one parse.
    controls.setdefault('occasion_scope',scenario)
    # v126 supplies its scope explicitly; select the same pipeline directly to
    # avoid a second parser/model call or another interpretation fallback.
    from . import review_request_v125
    if 'occasion_reader' not in controls:
        from .activity_occasion import interpret_for_review
        controls['occasion_reader']=lambda text:interpret_for_review(text,reviewer_query=True,informal_wearer=True).model_dump(mode='json')
    v=review_request_v125.interpret(goal,occasion,requirements,conversation=conversation.plan,event_reader=conversation.events,condition_compiler=conversation.compile_conditions,wearer_reader=parent.wearer,**controls)
    return correct(parent.upgrade(v))


def replay_retained(value):
    if value['version']==VERSION:return validate(deepcopy(value),value['sources'])
    return correct(parent.replay_retained(value))


def validate(value,sources):
    assembler.validate(value,sources,expected_version=VERSION)
    for c in value['clauses']:
        d=c['document']
        if d['grammar_version'] in (parent.parent.review_conditions.VERSION,conversation.CONDITION_VERSION,'review-boolean-conditions-1.0.0'):
            parent.parent.review_conditions.validate(d)
            if d['revision']!=digest(dict(source=c['source']['text'],document={k:x for k,x in d.items() if k!='revision'})):raise ValueError('Reviewer condition source changed')
    return value
