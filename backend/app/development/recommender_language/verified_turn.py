"""Post-validation grammar boundaries over the same offline turn executor."""
from copy import deepcopy
from uuid import uuid4
from app.application.nlp.compositional_input_v1 import normalize
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
from app.development.mixed_wardrobe.semantic_dialogue_relations import descriptors
from . import turn_execution as engine,verified_candidate,soft_selection
from .issues import GenuineAmbiguity,ImplementationLimit

def reference_property(raw,doc,parent):
    actors=[t for t in doc if t.dep_ in ('nsubj','nsubjpass')]
    roots=[t for t in doc if t.dep_=='ROOT']
    if len(roots)!=1 or len(actors)!=1 or actors[0].lower_ not in ('it','they'):return None
    root=roots[0];matches=descriptors(doc.text,doc)
    if not matches or not any(t.lower_ in ('must','shall') and t.head==root for t in doc):return None
    if not any(a<=root.idx<root.idx+len(root)<=b for a,b,_,_ in matches):return None
    roles={g['role'] for g in (parent.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) if g['quantifier']=='exists'}|{w['role'] for w in parent.get('soft_wishes',[])}
    if len(roles)!=1:raise GenuineAmbiguity('multiple_possible_garment_references')
    for t in doc:
        if any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in matches) or t==actors[0] or t.is_punct:continue
        if t.head==root and (t.dep_ in ('aux','auxpass') and t.lemma_ in ('must','shall','be') or t.dep_=='neg' or t.lower_=='too' and t.dep_=='advmod'):continue
        raise ImplementationLimit('unsupported_referenced_property_scope')
    if len({field for a,b,field,value in matches})!=len(matches):raise ImplementationLimit('referenced_property_disjunction_unimplemented')
    conditions=[];spans=[]
    for i,(a,b,field,value) in enumerate(matches,1):
        conditions.append(dict(id=f'c{i:02d}',attribute=field,operator='contains_any' if field in ('style','material') else 'in',values=[value]))
        spans.append(dict(condition_id=f'c{i:02d}',source='nlp',start=a,end=b,text=doc.text[a:b]))
    quantifier='none' if any(t.dep_=='neg' and t.head==root for t in doc) else 'exists'
    bound=AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=[dict(id='g01',role=next(iter(roles)),quantifier=quantifier,conditions=conditions)]))
    return dict(request=dict(intent='outfit_recommendation',occasion=None,style=None,colours=None,garment_categories=None,formality=None),normalization=normalize(raw),optional=None,soft_wishes=[],
        hard_intent=AttributeIntent.capture(doc.text,None,bound,spans,verified_candidate.identity(),AttributeEvidencePolicy.load().sha256).to_dict(),
        reference_binding=dict(parent_document_sha256=digest(parent),role=next(iter(roles)),source=dict(start=actors[0].idx,end=actors[0].idx+len(actors[0]),text=actors[0].text)))

def alternative(raw,doc):
    targets=[t for t in doc if t.lemma_ in ('outfit','clothes','clothing') and any(c.lower_=='another' and c.dep_ in ('det','amod') for c in t.children)]
    if len(targets)!=1:return False
    target=targets[0];verb=target.head
    if verb.lemma_ not in ('give','recommend','suggest','choose','pick','have') or target.dep_ not in ('dobj','obj'):return False
    for t in doc:
        if t.is_punct or t in (verb,target) or t.head==target and t.lower_=='another' or t.lemma_=='please':continue
        if t.head==verb and t.dep_ in ('nsubj','dative') and t.lower_ in ('i','we','you','me','us'):continue
        if t.dep_=='aux' and t.head==verb and t.lower_ in ('can','could','would'):continue
        if t.lower_=='for' and t.dep_ in ('dative','prep') and t.head==verb and len(list(t.children))==1 and next(iter(t.children)).lower_ in ('me','us'):continue
        if t.dep_=='pobj' and t.lower_ in ('me','us') and t.head.lower_=='for' and t.head.head==verb:continue
        raise ImplementationLimit('alternative_contains_an_unhandled_new_condition')
    return True

def turn(catalog,state,raw,doc,*,owner,wearer,parent_id,evidence=None,personal=None,independent=False,interpret_request=None):
    engine.verify(state,catalog,owner,wearer,parent_id)
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Changed turn source')
    if alternative(raw,doc):
        parent=state['document'];result=soft_selection.select(catalog,parent,wearer,parent.get('soft_wishes',[]),seen=state['seen'],personal=personal,independent=independent)
        selected=result['selection']['selected'];updated=dict(owner=owner,wearer=wearer,parent_id=str(uuid4()),catalog_sha256=state['catalog_sha256'],document=deepcopy(parent),seen=deepcopy(state['seen'])+([selected] if selected else []),depth=state['depth']+1)
        updated['state_sha256']=digest(updated)
        return dict(state=updated,result=result,operation='alternative',research_only=True,publication='withheld',requires_server_owned_parent=True)
    def interpreter(r,d):
        edit=reference_property(r,d,state['document'])
        return edit if edit is not None else interpret_request(r,d) if interpret_request else verified_candidate.interpret(r,d,evidence=evidence)
    return engine.turn(catalog,state,raw,doc,owner=owner,wearer=wearer,parent_id=parent_id,personal=personal,independent=independent,interpreter=interpreter)
