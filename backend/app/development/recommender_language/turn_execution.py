"""Executable offline dialogue over interpreted sources and unchanged scoring.

States are research objects, never external authorization. A production adapter
would need its existing server-owned parent verification before calling here.
"""
from copy import deepcopy
from uuid import uuid4
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest,AttributeRequestError
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
from app.application.nlp.compositional_input_v1 import normalize
from app.development.mixed_wardrobe import core
from app.development.mixed_wardrobe.semantic_dialogue_relations import descriptors
from . import next_candidate,soft_selection,dialogue
from .issues import ImplementationLimit,GenuineAmbiguity,RequirementConflict

def start(catalog,document,wearer,*,parent_id=None,personal=None):
    document=deepcopy(document)
    if 'soft_wishes' not in document:
        optional=document.get('optional')
        document['soft_wishes']=[] if optional is None else [dict(id='w01',role=optional['role'],quantifier=optional['quantifier'],predicates=[dict(p,negative=False) for p in optional['predicates']],source=dict(kind='retained_compiled_interpretation',document_sha256=digest(document),spans=deepcopy(optional['spans'])))]
    result=soft_selection.select(catalog,document,wearer,document.get('soft_wishes',[]),personal=personal)
    state=dict(owner=catalog['fixture']['owner_id'],wearer=wearer,parent_id=parent_id or str(uuid4()),catalog_sha256=core.digest(catalog),document=deepcopy(document),seen=[result['selection']['selected']] if result['selection']['selected'] else [],depth=0)
    state['state_sha256']=digest(state)
    return dict(state=state,result=result)

def verify(state,catalog,owner,wearer,parent_id):
    if digest({k:v for k,v in state.items() if k!='state_sha256'})!=state['state_sha256']:raise ValueError('Changed parent state')
    if (owner,wearer,parent_id,core.digest(catalog))!=(state['owner'],state['wearer'],state['parent_id'],state['catalog_sha256']):raise ValueError('Foreign or stale parent scope')
    if owner!=catalog['fixture']['owner_id'] or wearer not in catalog['fixture']['profiles']:raise ValueError('Foreign wardrobe')
    if state['depth']>=9:raise ImplementationLimit('turn_limit_reached')

def referential_edit(raw,doc,parent):
    actors=[t for t in doc if t.dep_=='nsubj']
    roots=[t for t in doc if t.dep_=='ROOT']
    make=len(roots)==1 and roots[0].lemma_=='make'
    complements=[t for t in roots[0].children if t.dep_ in ('ccomp','xcomp','oprd') and any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in descriptors(doc.text,doc))] if make else []
    replace=make and any(t.lemma_=='instead' and t.dep_=='advmod' and t.head in [roots[0],*complements] for t in doc)
    if make:
        objects=[t for t in roots[0].children if t.dep_ in ('dobj','obj')]
        actors=objects or [t for c in complements for t in c.children if t.dep_=='nsubj']
    if len(actors)!=1 or actors[0].lower_ not in ('it','they'):return None
    if not make and (len(roots)!=1 or roots[0].lemma_!='be' or not any(t.lower_ in ('must','shall') for t in roots[0].children)):return None
    roles={g['role'] for g in (parent.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if g['quantifier']=='exists'}
    roles.update(w['role'] for w in parent.get('soft_wishes',[]))
    if len(roles)!=1:raise GenuineAmbiguity('multiple_possible_garment_references')
    if make and not replace:raise GenuineAmbiguity('confirm_whether_the_required_attribute_should_change')
    role=next(iter(roles));matches=descriptors(doc.text,doc)
    if not matches:raise ImplementationLimit('unmapped_referenced_attribute')
    covered={t.i for t in doc if any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in matches)}
    for t in doc:
        if t.i in covered or t.is_punct or t==actors[0] or t==roots[0] or t.lower_ in ('must','shall'):continue
        if replace and t.lemma_=='instead' and t.head in [roots[0],*complements]:continue
        if t.lower_=='too' and t.idx>max(a for a,b,f,v in matches):continue
        raise ImplementationLimit('unsupported_referential_modifier')
    conditions=[];spans=[]
    for i,(a,b,field,value) in enumerate(matches,1):
        cid=f'c{i:02d}';conditions.append(dict(id=cid,attribute=field,operator='contains_any' if field in ('style','material') else 'in',values=[value]));spans.append(dict(condition_id=cid,source='nlp',start=a,end=b,text=doc.text[a:b]))
    parsed=AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=[dict(id='g01',role=role,quantifier='exists',conditions=conditions)]))
    result=dict(normalization=normalize(raw),request=dict(intent='outfit_recommendation',occasion=None,style=None,colours=None,garment_categories=None,formality=None),optional=None,soft_wishes=[],
        hard_intent=AttributeIntent.capture(doc.text,None,parsed,spans,next_candidate.identity(),AttributeEvidencePolicy.load().sha256).to_dict(),
        reference_binding=dict(role=role,parent_document_sha256=digest(parent),source=dict(start=actors[0].idx,end=actors[0].idx+len(actors[0]),text=actors[0].text)))
    if replace:
        fields={c['attribute'] for c in conditions}
        if len(fields)!=1 or not fields<={'primary_colour','pattern','style','sleeve_length'}:raise ImplementationLimit('unsupported_attribute_replacement')
        result['replace_required_axis']=dict(role=role,attribute=next(iter(fields)),source=dict(text=raw,source_sha256=digest(raw)))
    return result

def merge(parent,edit,*,replace_optional=False):
    result=deepcopy(parent);groups=[];bindings=[];n=0;revoked=[]
    replacement=edit.get('replace_required_axis')
    replacements=edit.get('replace_required_axes')
    if replacement and replacements:raise ValueError('Conflicting revision contracts')
    if replacements:
        if len({(r['role'],r['attribute']) for r in replacements})!=len(replacements):raise ValueError('Duplicate revision axis')
        for r in replacements:
            targets=[c for g in (parent.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if g['role']==r['role'] and g['quantifier']=='exists' for c in g['conditions'] if c['attribute']==r['attribute']]
            if not targets:raise GenuineAmbiguity('replacement_requires_an_existing_required_axis')
            revoked.extend(dict(condition_id=c['id'],document_sha256=digest(parent),replacement_source=deepcopy(r['source'])) for c in targets)
    elif replacement:
        targets=[c for g in (parent.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if g['role']==replacement['role'] and g['quantifier']=='exists' for c in g['conditions'] if c['attribute']==replacement['attribute']]
        if len(targets)!=1:raise GenuineAmbiguity('replacement_requires_one_explicit_required_axis')
        revoked=[dict(condition_id=targets[0]['id'],document_sha256=digest(parent),replacement_source=deepcopy(replacement['source']))]
    for document in (parent,edit):
        for g in (document.get('hard_intent') or {}).get('conditions',{}).get('groups',[]):
            copied=deepcopy(g);copied['id']=f'g{len(groups)+1:02d}'
            if document is parent and revoked:copied['conditions']=[c for c in copied['conditions'] if c['id'] not in {r['condition_id'] for r in revoked}]
            if not copied['conditions']:continue
            for c in copied['conditions']:
                original=c['id'];n+=1;c['id']=f'c{n:02d}';bindings.append(dict(condition_id=c['id'],document_sha256=digest(document),source_condition_id=original))
            groups.append(copied)
    try:conditions=AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=groups)).to_dict() if groups else None
    except AttributeRequestError as e:
        if e.status=='AttributeConflict':raise RequirementConflict(e.reason) from e
        raise
    # Explicit multi-source representation; no counterfeit merged NLP spans.
    result['hard_intent']=dict(version='research-multisource-hard-0.1.0',conditions=conditions,bindings=bindings,documents={digest(d):deepcopy(d) for d in (parent,edit)}) if conditions else None
    old=deepcopy(parent.get('soft_wishes',[]));new=deepcopy(edit.get('soft_wishes',[]))
    if replace_optional:
        if len(new)!=1:raise GenuineAmbiguity('which_optional_wish_should_replace_which')
        targets=[i for i,w in enumerate(old) if w['role']==new[0]['role']]
        if len(targets)!=1:raise GenuineAmbiguity('optional_replacement_has_multiple_or_no_targets')
        old.pop(targets[0])
    wishes=old+new
    for i,w in enumerate(wishes,1):w['id']=f'w{i:02d}'
    soft_selection.validate(wishes);result['soft_wishes']=wishes
    if edit['request'].get('context'):
        result['request']=deepcopy(edit['request'])
        for field in ('evaluation_request','interview_default'):
            result.pop(field,None)
            if field in edit:result[field]=deepcopy(edit[field])
    result['revoked_conditions']=revoked
    result['source_turns']=[digest(parent),digest(edit)];result['revision']=digest({k:v for k,v in result.items() if k!='revision'})
    return result

def turn(catalog,state,raw,doc,*,owner,wearer,parent_id,personal=None,independent=False,interpreter=None):
    verify(state,catalog,owner,wearer,parent_id)
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Changed turn source')
    parent=state['document'];operation='edit';seen=()
    bound=dialogue.bind(parent,owner=owner,wearer=wearer,parent_id=parent_id,catalog_sha256=core.digest(catalog))
    if any(t.lower_=='another' for t in doc):
        try:dialogue.alternative_from_source(bound,raw,doc,owner=owner,wearer=wearer,parent_id=parent_id,catalog_sha256=core.digest(catalog))
        except dialogue.TurnClarification as e:raise ImplementationLimit(str(e)) from e
        operation='alternative';document=parent;seen=state['seen']
    else:
        edit=referential_edit(raw,doc,parent)
        if edit is None:edit=(interpreter or next_candidate.interpret)(raw,doc)
        replace=any(t.lemma_=='instead' and t.dep_=='advmod' and t.head.lemma_ in ('prefer','love','wish') for t in doc)
        operation='replace_required_axis' if edit.get('replace_required_axis') else 'replace_optional' if replace else 'add_optional' if edit.get('soft_wishes') else 'add_conditions'
        document=merge(parent,edit,replace_optional=replace)
    result=soft_selection.select(catalog,document,wearer,document.get('soft_wishes',[]),seen=seen,personal=personal,independent=independent)
    selected=result['selection']['selected'];next_seen=list(seen)+([selected] if selected else [])
    updated=dict(owner=owner,wearer=wearer,parent_id=str(uuid4()),catalog_sha256=core.digest(catalog),document=deepcopy(document),seen=next_seen,depth=state['depth']+1)
    updated['state_sha256']=digest(updated)
    return dict(state=updated,result=result,operation=operation,research_only=True,publication='withheld',requires_server_owned_parent=True)
