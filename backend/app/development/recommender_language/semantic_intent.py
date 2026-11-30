"""Semantic authority for context; linguistic authority for source and operators.

Fixed experimental admission gates, not calibrated confidence or fashion rules.
The existing NLI model supplies all scores; no nearest-label fallback exists.
"""
from copy import deepcopy
import math
from app.development.mixed_wardrobe import semantic_model
from app.development.mixed_wardrobe.semantic_dialogue_relations import nominal_heads,descriptors
from app.domain.value_objects.attribute_conditions import digest
from .issues import ImplementationLimit,GenuineAmbiguity

VERSION='source-bound-nli-context-0.1.0'
CONTEXTS=semantic_model.CONTEXTS
ROLES={
 'presenter':'The speaker is personally giving the presentation.',
 'attendee':'The speaker is attending the presentation as an audience member.',
 'candidate':'The speaker is the applicant being interviewed for a job.',
 'interviewer':'The speaker is interviewing job applicants.',
 'guest':'The speaker is attending somebody else\'s wedding as a guest.'}
MIN_ENTAILMENT=.55
MIN_MARGIN=.08
ROLE_ENTAILMENT=.60
ROLE_MARGIN=.12
GENERIC={'outfit','clothes','clothe','clothing','garment','thing','something','anything','option','suggestion','advice','help','appearance','look','style','colour','color','pattern','material','preference','requirement','occasion','situation','choice','improvement','detail'}
SPEECH={'suggest','recommend','give','choose','pick','find','need','want','wear','prefer','love','wish','like','help','make','look','appear','include','avoid','use'}

def plan(raw,doc,fragments):
    covered=fragments[3];garments=nominal_heads(doc.text,doc)
    ranges=[(s['start'],s['end']) for s in covered]
    desc=descriptors(doc.text,doc)
    def bound(t):return any(a<=t.idx<t.idx+len(t)<=b for a,b in ranges)
    seeds=[t for t in doc if t.pos_ in ('NOUN','PROPN') and t.i not in garments and t.lemma_.lower() not in GENERIC and not bound(t)
           and not any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in desc)
           and t.dep_ not in ('poss','amod')]
    # A category or unsupported modifier in a garment phrase cannot supply an
    # occasion merely because NLI associates it with a likely situation.
    seeds=[t for t in seeds if not any(a.i in garments for a in t.ancestors)]
    tokens=set()
    for t in seeds:
        node=t
        for ancestor in t.ancestors:
            if ancestor.lemma_ in SPEECH:break
            if ancestor.pos_ in ('VERB','AUX'):
                node=ancestor;break
        tokens.update(node.subtree)
    tokens={t for t in tokens if t.i not in garments and not bound(t) and not t.is_punct}
    indices=sorted(t.i for t in tokens)
    # Join original tokens without rewriting their meaning. All exact spans
    # remain in the plan; no normalized sentence is fabricated as evidence.
    premise=' '.join(doc[i].text for i in indices)
    value=dict(version=VERSION,raw_sha256=digest(raw),normalized_sha256=digest(doc.text),indices=indices,
        spans=[dict(start=t.idx,end=t.idx+len(t),text=t.text) for t in sorted(tokens,key=lambda t:t.i)],
        premise=premise or doc.text,has_event_source=bool(seeds),seed_indices=[t.i for t in seeds],
        hypotheses={**CONTEXTS,**ROLES})
    value['plan_sha256']=digest(value)
    return value

def validate(plan,evidence):
    if evidence is None:raise ImplementationLimit('model_context_evidence_missing')
    if evidence.get('plan_sha256')!=plan['plan_sha256'] or evidence.get('model_identity')!=semantic_model.identity():raise ValueError('Changed semantic model/source binding')
    scores=evidence.get('probabilities')
    if type(scores) is not dict or set(scores)!=set(plan['hypotheses']):raise ValueError('Incomplete semantic score inventory')
    for values in scores.values():
        if type(values) is not list or len(values)!=3 or any(type(v) not in (float,int) or not math.isfinite(v) or not 0<=v<=1 for v in values) or abs(sum(values)-1)>1e-5:raise ValueError('Invalid NLI distribution')
    return scores

def resolve(plan,evidence,doc):
    scores=validate(plan,evidence)
    if not plan['has_event_source']:return dict(context='none',role='unspecified',indices=[],plan=deepcopy(plan),evidence=deepcopy(evidence))
    ranked=sorted(CONTEXTS,key=lambda k:(-scores[k][1],k));winner=ranked[0];margin=scores[winner][1]-scores[ranked[1]][1]
    if scores[winner][1]<MIN_ENTAILMENT or scores[winner][1]<=max(scores[winner][0],scores[winner][2]) or margin<MIN_MARGIN:
        raise ImplementationLimit('semantic_context_not_established')
    indices=plan['indices'];nodes=[doc[i] for i in indices]
    # Explicit source persons, modal conditions and negation cannot be replaced
    # with the model's generic "someone" hypothesis.
    events=[t for t in nodes if t.pos_ in ('VERB','AUX') and (t.lemma_ not in SPEECH or any(c.dep_ in ('dobj','obj') and c.lemma_ not in GENERIC|semantic_model.GARMENTS for c in t.children))]
    for event in events:
        actors=[t for t in event.children if t.dep_ in ('nsubj','nsubjpass')]
        group=[n for t in actors for n in [t,*[c for c in t.children if c.dep_=='conj']]]
        if any(t.lower_ in ('i','we') for t in group):continue
        # Event scheduling predicates can have the event itself as subject.
        # They cannot establish a human role; role NLI is checked separately.
        if event.lemma_ in ('start','begin','end','be'):continue
        if actors:raise GenuineAmbiguity('event_participant_is_not_bound_to_the_wearer')
    role='unspecified'
    allowed=('presenter','attendee') if winner=='academic.presentation' else ('candidate','interviewer') if winner=='professional.job_interview' else ('guest',) if winner=='ceremony.wedding' else ()
    if allowed:
        order=sorted(allowed,key=lambda k:(-scores[k][1],k));top=order[0]
        margin=scores[top][1]-(scores[order[1]][1] if len(order)>1 else 0)
        if scores[top][1]>=ROLE_ENTAILMENT and scores[top][1]>max(scores[top][0],scores[top][2]) and margin>=ROLE_MARGIN:role=top
    if winner in ('academic.presentation','professional.job_interview') and role=='unspecified':raise GenuineAmbiguity('participant_role_not_established')
    return dict(context=winner,role=role,indices=indices,plan=deepcopy(plan),evidence=deepcopy(evidence))

def cover(resolved,doc,coverage):
    # Event meaning is consumed as a semantic unit. Clothing predicates and all
    # logical operators continue through the separate condition verifier.
    desc=descriptors(doc.text,doc);blocked={'must','shall','required','unless','if','whether','not','no','never','without','except','or','either','every','all','only'}
    for i in resolved['indices']:
        t=doc[i]
        if t.lower_ in blocked or t.dep_=='neg':continue
        if any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in desc) and not (t.dep_ in ('amod','compound') and t.head.pos_ in ('NOUN','PROPN') and t.head.lemma_ not in GENERIC|semantic_model.GARMENTS):continue
        if t.lemma_ in SPEECH:continue
        coverage.append(dict(start=t.idx,end=t.idx+len(t),reason='model_verified_event_unit'))
