"""Bounded offline partial understanding and natural role clarification.

Known meaning is not permission to ignore an unresolved condition. No model
loading, production route, durable database or externally trusted state JSON.
"""
from copy import deepcopy
from uuid import uuid4
import time,hashlib
from pathlib import Path
from app.application.nlp.compositional_input_v1 import normalize
from app.domain.value_objects.attribute_conditions import digest,AttributeRequestError
from app.development.mixed_wardrobe import semantic_model
from app.development.mixed_wardrobe.semantic_dialogue_relations import nominal_heads,negative
from . import next_actions,next_binding,semantic_intent,verified_semantics,verified_source,verified_candidate,soft_selection,framing,next_source,coverage,verified_turn,turn_execution
from .issues import ImplementationLimit,GenuineAmbiguity

VERSION='partial-recommender-understanding-0.4.1'

def identity():
    return hashlib.sha256(VERSION.encode()+Path(__file__).read_bytes()+bytes.fromhex(verified_candidate.identity())+b''.join(Path(m.__file__).read_bytes() for m in (next_source,coverage,verified_turn,turn_execution))).hexdigest()

def parts(raw,doc):
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Source document changed')
    work=list(doc.text);actions=next_actions.analyze(doc,doc.text)
    for a,b in actions['mask_spans']:
        for i in range(a,b):
            if work[i] not in ',;.!?':work[i]=' '
    return next_binding.garments(''.join(work),doc,improved=True)

def prepare(raw,doc):return semantic_intent.plan(raw,doc,parts(raw,doc))

def issue(error):
    kind=getattr(error,'failure_kind','contradictory_requirements' if getattr(error,'status',None)=='AttributeConflict' else 'implementation_limit')
    unresolved=[dict(start=r['start'],end=r['end'],text=r['text']) for r in getattr(error,'ledger',[]) if r['kind']=='unresolved']
    message='I kept the parts I could establish, but cannot reliably interpret the remaining condition. No outfit has been selected.'
    if kind=='contradictory_requirements':message='These clothing requirements conflict. Please choose which requirement should change; no outfit has been selected.'
    elif kind=='genuine_ambiguity':message='I need one detail to establish whose activity or clothing you mean. Your understood conditions have been kept.'
    if getattr(error,'reason',None)=='multiple_occasions_in_one_outfit_request_unavailable':message='Your request names more than one occasion. I cannot currently evaluate one outfit for multiple occasions together. Your clothing conditions have been kept; no outfit has been selected.'
    return dict(field='request',kind=kind,code=getattr(error,'reason',str(error)),message=message,unresolved_spans=unresolved,context_alternatives=deepcopy(getattr(error,'contexts',[])),choices=[])

def base(raw):return dict(version=VERSION,research_only=True,publication='withheld',raw=raw,status='pending',document=None,known=dict(hard_conditions=None,wishes=[],context=None),issues=[],selection_permitted=False)

def resolve(raw,doc,evidence,fragments):
    """Use established source grammar when semantic confidence cannot decide.

    The older pure assembler must verify the ENTIRE request, including all
    operators and clothing predicates. It is not a nearest-context fallback.
    Real NLI scores and their original plan are preserved without adjustment.
    """
    plan=semantic_intent.plan(raw,doc,fragments)
    semantic_intent.validate(plan,evidence)
    grammar=None
    try:
        copied=next_binding.Fragments(deepcopy(tuple(fragments)),deepcopy(fragments.wishes))
        grammar=next_source.analyze(raw,doc,fragments_override=copied,allow_role_question=True,allow_request_frames=True)
    except AttributeRequestError as error:
        if error.reason=='multiple_occasions_in_one_outfit_request_unavailable':raise
    try:resolved=verified_semantics.resolve(plan,evidence,doc,allow_partial=True)
    except ImplementationLimit as error:
        if error.reason!='semantic_context_not_established':raise
        resolved=None
    if resolved is None or resolved['context']=='none':
        if grammar is None or grammar['context']=='none':
            if resolved is None:raise ImplementationLimit('semantic_context_not_established')
            return resolved,None
        analysis=grammar
        verified_semantics.verify_participants(doc,plan['indices'] or range(len(doc)))
        resolved=dict(context=analysis['context'],role=analysis['role'],indices=[t.i for t in doc if any(a<=t.idx<t.idx+len(t)<=b for a,b in analysis['event_spans'])],
            plan=deepcopy(plan),evidence=deepcopy(evidence),role_authority='existing_source_grammar',context_authority='existing_source_grammar',role_spans=[],
            source_coverage_sha256=digest(analysis['coverage_ledger']))
        if analysis['role']=='unspecified' and analysis['context'] in ('professional.job_interview','academic.presentation'):
            presentation=analysis['context']=='academic.presentation'
            resolved['pending']=dict(field='role',kind='genuine_ambiguity',choices=['presenter','attendee'] if presentation else ['candidate','interviewer'],
                message='I understood the occasion. Are you giving the presentation or attending it?' if presentation else 'I understood this as a job interview. Are you the applicant or the interviewer?')
        analysis['semantic_context_resolution']=resolved
        return resolved,analysis
    if grammar is not None and grammar['context']!='none' and grammar['context']!=resolved['context']:
        error=ImplementationLimit('context_interpretations_disagree');error.contexts=[grammar['context'],resolved['context']];raise error
    return resolved,None

def understand(raw,doc,*,evidence):
    value=base(raw)
    try:
        fragments=parts(raw,doc)
        value['known']['hard_conditions']=fragments[0].to_dict() if fragments[0] else None
        value['known']['wishes']=deepcopy(fragments.wishes)
        if verified_semantics.own_wedding(doc):raise ImplementationLimit('non_guest_wedding_policy_unavailable')
        resolved,analysis=resolve(raw,doc,evidence,fragments)
        if resolved['context']!='none':value['known']['context']=dict(situation=resolved['context'],role=resolved['role'],authority=resolved.get('context_authority','source_bound_nli'),model_evidence=deepcopy(evidence))
        if resolved.get('pending'):
            value['issues']=[deepcopy(resolved['pending'])];return value
        if analysis is None:analysis=verified_source.analyze(raw,doc,evidence,established=resolved,fragments_override=fragments,allow_request_frames=True)
        document=verified_candidate.compile_analysis(raw,analysis,doc)
        document['understanding_version']=VERSION;document['partial_assembly_sha256']=identity()
        document['revision']=digest({k:v for k,v in document.items() if k!='revision'})
        value.update(status='ready',document=document,selection_permitted=True)
    except AttributeRequestError as error:
        value['issues']=[issue(error)]
    return value

def answer_role(raw,doc,allowed,evidence):
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Answer source changed')
    plan=prepare(raw,doc);scores=semantic_intent.validate(plan,evidence)
    if nominal_heads(doc.text,doc):raise ImplementationLimit('answer_contains_additional_clothing_conditions')
    # An answer cannot hide a new constraint or an unknown property in a role
    # selection. Its entire content must be a role statement.
    speech={'i','we','be','will','would','am','the','a','an','it','this','that','presentation','interview','as','to','give','present','attend','watch','listen','apply','applicant','candidate','interviewer','presenter','attendee','audience','member','guest','my','role'}
    if any(t.lower_ in ('not','never','if','unless','maybe','perhaps','must') or t.dep_=='neg' for t in doc):raise GenuineAmbiguity('positive_role_answer_not_established')
    if any(not(t.is_punct or t.pos_ in ('DET','PRON','AUX','ADP','PART') or t.lemma_.lower() in speech) for t in doc):raise ImplementationLimit('role_answer_has_unhandled_meaning')
    context='academic.presentation' if 'presenter' in allowed else 'professional.job_interview'
    source_bindings=framing.role_bindings(doc,context)
    if any(r not in allowed for r,t in source_bindings):raise GenuineAmbiguity('answer_role_does_not_match_known_occasion')
    bindings=[(r,t) for r,t in source_bindings if r in allowed]
    for t in doc:
        if framing.wearer_actor(t) is not True:continue
        if context=='academic.presentation' and t.pos_=='VERB' and t.lemma_ in ('present','give','attend','watch'):
            bindings.append(('attendee' if t.lemma_ in ('attend','watch') else 'presenter',t))
    roles={r for r,t in bindings}
    authority='user_source_grammar'
    if not roles:
        ranked=sorted(allowed,key=lambda k:-scores[k][1]);top=ranked[0]
        if scores[top][1]>=semantic_intent.ROLE_ENTAILMENT and scores[top][1]-scores[ranked[1]][1]>=semantic_intent.ROLE_MARGIN:roles={top};authority='user_source_bound_nli'
    if len(roles)!=1:raise GenuineAmbiguity('role_answer_is_not_specific_enough')
    return dict(value=next(iter(roles)),authority=authority,source=dict(raw=raw,normalized_text=doc.text,source_sha256=digest(raw)),model_evidence=deepcopy(evidence))

class Conversation:
    """Small owner-bound research store. Not a production authentication layer."""
    def __init__(self,ttl=1200):self.states={};self.ttl=ttl
    def open(self,raw,doc,*,evidence,owner,wearer,catalog):
        if owner!=catalog['fixture']['owner_id'] or wearer not in catalog['fixture']['profiles']:raise ValueError('Foreign wardrobe scope')
        if len(self.states)>=16:raise ImplementationLimit('research_conversation_capacity')
        value=understand(raw,doc,evidence=evidence);sid=str(uuid4())
        self.states[sid]=dict(owner=owner,wearer=wearer,catalog_sha256=digest(catalog),source_doc=doc,evidence=deepcopy(evidence),value=value,revision=digest(value),expires=time.monotonic()+self.ttl)
        return self.view(sid)
    def view(self,sid):
        state=self.states[sid]
        return dict(id=sid,revision=state['revision'],understanding=deepcopy(state['value']))
    def verify(self,sid,owner,wearer,revision,catalog):
        s=self.states.get(sid)
        if s is None or s['expires']<=time.monotonic():raise LookupError('Clarification expired')
        if (owner,wearer,revision,digest(catalog))!=(s['owner'],s['wearer'],s['revision'],s['catalog_sha256']):raise ValueError('Changed or foreign clarification state')
        return s
    def answer(self,sid,raw,doc,*,evidence,owner,wearer,revision,catalog):
        state=self.verify(sid,owner,wearer,revision,catalog);before=state['value'];questions=before['issues']
        if len(questions)!=1 or questions[0]['field']!='role':raise ImplementationLimit('this_unresolved_condition_requires_a_revised_request')
        binding=answer_role(raw,doc,questions[0]['choices'],evidence)
        original=before['raw'];original_doc=state['source_doc'];fragments=parts(original,original_doc)
        resolved,analysis=resolve(original,original_doc,state['evidence'],fragments)
        resolved.update(role=binding['value'],role_authority='user_clarification',role_spans=[],clarification_source=binding);resolved.pop('pending',None)
        if analysis is None:analysis=verified_source.analyze(original,original_doc,state['evidence'],established=resolved,fragments_override=fragments,allow_request_frames=True)
        else:
            analysis['role']=binding['value'];analysis['role_span']=analysis['event_spans'][0] if analysis['event_spans'] else None
            analysis['semantic_context_resolution']=resolved
        document=verified_candidate.compile_analysis(original,analysis,original_doc)
        document['role_clarification']=binding;document['semantic_metadata']['role_authority']='user_clarification'
        document['understanding_version']=VERSION;document['partial_assembly_sha256']=identity()
        document['revision']=digest({k:v for k,v in document.items() if k!='revision'})
        value=deepcopy(before);value.update(status='ready',document=document,issues=[],selection_permitted=True)
        value['known']['context']['role']=binding['value'];value['known']['context']['role_authority']='user_clarification'
        assert value['known']['hard_conditions']==before['known']['hard_conditions'] and value['known']['wishes']==before['known']['wishes']
        state.update(value=value,revision=digest(value));return self.view(sid)
    def execute(self,sid,*,owner,wearer,revision,catalog,independent=False):
        state=self.verify(sid,owner,wearer,revision,catalog);value=state['value']
        if not value['selection_permitted']:raise ImplementationLimit('unresolved_request_not_executable')
        return soft_selection.select(catalog,value['document'],wearer,value['document']['soft_wishes'],independent=independent)

def refine(catalog,parent_state,raw,doc,*,owner,wearer,parent_id,evidence,independent=False):
    """Reuse verified executable refinement; unresolved edits leave parent intact."""
    interpreted={}
    def interpret(r,d):
        value=understand(r,d,evidence=evidence)
        if not value['selection_permitted']:
            error=ImplementationLimit('refinement_has_unresolved_meaning');error.partial=value;raise error
        interpreted['edit']=value['document']
        return value['document']
    result=verified_turn.turn(catalog,parent_state,raw,doc,owner=owner,wearer=wearer,parent_id=parent_id,evidence=evidence,independent=independent,interpret_request=interpret)
    if result['state']['document']['request'].get('context')!=parent_state['document']['request'].get('context'):
        result['operation']='change_occasion'
        changed=result['state']['document'];edit=interpreted['edit']
        changed['context_change']=dict(source_document=deepcopy(edit),source_document_sha256=digest(edit),previous_context=deepcopy(parent_state['document']['request'].get('context')))
        changed['model_context_resolution']=deepcopy(edit['model_context_resolution'])
        changed['revision']=digest({k:v for k,v in changed.items() if k!='revision'})
        result['state']['state_sha256']=digest({k:v for k,v in result['state'].items() if k!='state_sha256'})
    return result
