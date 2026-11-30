"""Post-validation source verification; real model scores are never repaired."""
from copy import deepcopy
from app.domain.value_objects.attribute_conditions import digest
from . import semantic_intent as original,framing
from .issues import ImplementationLimit,GenuineAmbiguity

def own_wedding(doc):
    for t in doc:
        if t.lemma_!='wedding':continue
        node=t;phrase=[t]
        while node.dep_ in ('compound','amod') and node.head.pos_ in ('NOUN','PROPN'):
            node=node.head;phrase.append(node)
        if any(c.dep_=='poss' and c.lower_ in ('my','our') for n in phrase for c in n.children):return True
    return False

def verify_participants(doc,indices):
    nodes=[doc[i] for i in indices]
    for event in nodes:
        if event.pos_ not in ('VERB','AUX'):continue
        # An object's relative clause describes that participant, not a second
        # wearer. Its text remains in model/source evidence; it is not erased.
        if event.dep_=='relcl' and event.head.dep_ in ('dobj','obj','pobj'):continue
        if event.lemma_ in original.SPEECH and not any(c.dep_ in ('dobj','obj') and c.lemma_ not in original.GENERIC|original.semantic_model.GARMENTS for c in event.children):continue
        actors=[t for t in event.children if t.dep_ in ('nsubj','nsubjpass')]
        group=[n for t in actors for n in [t,*[c for c in t.children if c.dep_=='conj']]]
        if any(t.lower_ in ('i','we') for t in group) or event.lemma_ in ('start','begin','end','be'):continue
        if actors:raise GenuineAmbiguity('event_participant_is_not_bound_to_the_wearer')

def resolve(plan,evidence,doc,*,allow_partial=False):
    scores=original.validate(plan,evidence)
    if not plan['has_event_source']:return dict(context='none',role='unspecified',indices=[],plan=deepcopy(plan),evidence=deepcopy(evidence),role_authority='not_applicable')
    order=sorted(original.CONTEXTS,key=lambda k:(-scores[k][1],k));winner=order[0]
    if scores[winner][1]<original.MIN_ENTAILMENT or scores[winner][1]<=max(scores[winner][0],scores[winner][2]) or scores[winner][1]-scores[order[1]][1]<original.MIN_MARGIN:raise ImplementationLimit('semantic_context_not_established')
    if winner=='ceremony.wedding' and own_wedding(doc):raise ImplementationLimit('non_guest_wedding_policy_unavailable')
    verify_participants(doc,plan['indices'])
    nodes=[doc[i] for i in plan['indices']]
    allowed=('presenter','attendee') if winner=='academic.presentation' else ('candidate','interviewer') if winner=='professional.job_interview' else ('guest',) if winner=='ceremony.wedding' else ()
    bindings=[(role,t) for role,t in framing.role_bindings(doc,winner) if role in allowed]
    if winner=='professional.job_interview':
        for t in doc:
            if t.lemma_!='interview' or t.pos_!='VERB' or framing.wearer_actor(t) is not True:continue
            passive=any(c.dep_ in ('auxpass','nsubjpass') for c in t.children)
            if passive:bindings.append(('candidate',t))
            elif any(c.dep_ in ('dobj','obj') for c in t.children):bindings.append(('interviewer',t))
    source_roles={r for r,t in bindings}
    if len(source_roles)>1:raise GenuineAmbiguity('conflicting_explicit_participant_roles')
    role=next(iter(source_roles),'unspecified');authority='source_grammar' if source_roles else 'not_established'
    if allowed and not source_roles:
        ranked=sorted(allowed,key=lambda k:(-scores[k][1],k));top=ranked[0]
        gap=scores[top][1]-(scores[ranked[1]][1] if len(ranked)>1 else 0)
        if scores[top][1]>=original.ROLE_ENTAILMENT and scores[top][1]>max(scores[top][0],scores[top][2]) and gap>=original.ROLE_MARGIN:role=top;authority='source_bound_nli'
    if winner in ('academic.presentation','professional.job_interview') and role=='unspecified':
        # A clear activity whose semantic role we failed to understand is not
        # automatically a user's ambiguous request.
        kind='implementation_limit' if any(t.lower_ in ('i','we') and t.dep_ in ('nsubj','nsubjpass') for t in nodes) else 'genuine_ambiguity'
        if not allow_partial:
            if kind=='implementation_limit':raise ImplementationLimit('participant_role_understanding_unavailable')
            raise GenuineAmbiguity('participant_role_not_supplied')
        return dict(context=winner,role=role,indices=plan['indices'],plan=deepcopy(plan),evidence=deepcopy(evidence),role_authority=authority,role_spans=[],
            pending=dict(field='role',kind=kind,choices=list(allowed),message='I understood the occasion, but have not reliably established your role. Are you giving the presentation or attending it?' if winner=='academic.presentation' else 'I understood this as a job interview. Are you the applicant or the interviewer?'))
    return dict(context=winner,role=role,indices=plan['indices'],plan=deepcopy(plan),evidence=deepcopy(evidence),
        role_authority=authority,role_spans=[dict(start=t.idx,end=t.idx+len(t),text=t.text) for r,t in bindings if r==role],
        retained_model_scores_sha256=digest(evidence))
