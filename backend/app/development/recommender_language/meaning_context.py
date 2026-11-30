"""Source occasion intent and tentative NLI options; never model execution.

An activity can be requested without matching a registered wording. Rankings
can suggest a clarification, but cannot discharge that unresolved intention.
"""
from . import meaning_conditions as clothing
from app.development.mixed_wardrobe.semantic_dialogue_relations import COMMANDS

TEMPORAL={'today','tomorrow','tonight','day','night','evening','morning','afternoon','hour','week'}

def scopes(doc,negative,*,parent_context=None,role_tokens=(),person_nouns=()):
    heads=clothing.nominal_heads(doc.text,doc)
    attributes=clothing.descriptors(doc.text,doc)
    covered=lambda t:any(a<=t.idx<t.idx+len(t)<=b for a,b,_,_ in attributes)
    # A bare time reference is framing, but a time noun with an activity or
    # location is a potential occasion. Do not discard that semantic content.
    time_only=lambda t:t.lemma_ in TEMPORAL and not any(c!=t and c.pos_ in ('NOUN','PROPN','VERB') and c.lemma_ not in TEMPORAL and c.i not in heads and not covered(c) for c in t.subtree)
    output=[]
    def controlled_by(part,owner):
        verb=clothing.predicate(part)
        while verb is not None and verb!=owner and verb.dep_=='xcomp' and not any(c.dep_ in ('nsubj','nsubjpass') for c in verb.children):verb=clothing.predicate(verb.head)
        return verb==owner
    def add(token,kind):
        if negative(token):return
        parts=[t for t in token.subtree if t.text not in ('.',';') and not any(a.dep_=='conj' and a.head==token for a in [t,*t.ancestors] if a!=token)]
        if kind=='stated_activity':parts=[t for t in parts if t==token or controlled_by(t,token)]
        if not parts:return
        row=dict(start=min(t.idx for t in parts),end=max(t.idx+len(t) for t in parts),anchor=token.i,kind=kind)
        row['text']=doc.text[row['start']:row['end']]
        if not any(r['anchor']==row['anchor'] for r in output):output.append(row)
    for prep in doc:
        if prep.pos_!='ADP' or prep.lemma_ not in ('for','at','in','to'):continue
        if clothing.external_action(prep.head):continue
        objects=[c for t in prep.children if t.dep_ in ('pobj','pcomp') for c in [t,*t.conjuncts]]
        for target in objects:
            if target.i in heads or target.lemma_ in clothing.WHOLE|clothing.AXES or time_only(target) or covered(target):continue
            if target.lemma_=='code' and any(c.lemma_=='dress' for c in target.children):continue
            if target.i in role_tokens or prep.lemma_ in ('at','in') and target.lemma_ in ('audience','panel'):continue
            if parent_context=='professional.job_interview' and (prep.head.lemma_=='apply' or prep.head.i in role_tokens) and target.lemma_ in ('job','position','post'):continue
            if parent_context=='travel.journey' and target.lemma_ in ('trip','journey') and all(c.dep_ in ('det','poss') for c in target.children):continue
            if prep.lemma_!='for':
                if prep.head.lemma_ not in clothing.WHOLE and prep.head.i not in heads:continue
            if target.pos_=='PRON' and parent_context:continue
            add(target,'purpose' if prep.lemma_=='for' else 'activity_location')
    for token in doc:
        if token.dep_ in ('compound','amod') and token.head.lemma_ in clothing.WHOLE and token.pos_ in ('NOUN','PROPN') and token.lemma_ not in clothing.WHOLE|clothing.AXES|COMMANDS|clothing.REVISION_VERBS|clothing.REFERENCE_VERBS and not covered(token):
            add(token,'occasion_modifier')
        if token.pos_ not in ('VERB','AUX') or token.lemma_ in COMMANDS|clothing.REVISION_VERBS|clothing.REFERENCE_VERBS|clothing.EXTERNAL_ACTIONS or token.i in role_tokens:continue
        if clothing.external_action(token):continue
        if token.lemma_=='put' and any(c.lemma_=='on' and c.dep_=='prt' for c in token.children):continue
        actors=[c for c in token.children if c.dep_ in ('nsubj','nsubjpass')];inherited_actor=False;request_control=False
        if not actors and token.dep_=='conj':actors=[c for c in token.head.children if c.dep_ in ('nsubj','nsubjpass')]
        if not actors and token.dep_ in ('xcomp','advcl') and any(c.lower_=='to' and c.dep_ in ('aux','mark') for c in token.children) and clothing.agent(token) is not False:
            actors=[c for n in token.ancestors for c in n.children if c.dep_ in ('nsubj','nsubjpass')][:1]
            inherited_actor=True
            request_control=not actors and token.head.lemma_ in COMMANDS and any(c.i in heads or c.lemma_ in clothing.WHOLE for c in token.head.children)
        if not actors and not request_control or actors and not all(c.lower_ in clothing.FIRST for c in actors):continue
        local=[t for t in token.subtree if clothing.predicate(t)==token]
        # A first-person copula identifying the actor of a recognized role
        # clause is framing, not a second unsupported activity.
        if token.lemma_=='be' and any(c.dep_=='attr' and any(t.i in role_tokens for t in c.subtree) for c in token.children):continue
        nouns=[t for t in local if t.pos_ in ('NOUN','PROPN') and t.i not in heads and t.i not in role_tokens and t.lemma_ not in clothing.WHOLE|clothing.AXES|clothing.CONDITION_NOUNS and not covered(t)]
        # A garment that "goes with" a referenced garment is a clothing
        # relation, not a new activity. Other noun-less activities stay pending.
        coordination=token.lemma_=='go' and any(h.i in heads for h in token.head.subtree) and any(p.lemma_=='with' and any(c.dep_=='pobj' and (c.i in heads or c.lower_ in ('it','them','those','these')) for c in p.children) for p in token.children)
        if inherited_actor and not nouns and coordination:continue
        if nouns and all(t.lemma_ in person_nouns for t in nouns) and any(t.i in role_tokens for t in token.subtree):continue
        objects=[c for c in token.children if c.dep_ in ('dobj','obj','ccomp','xcomp')]
        if nouns or token.pos_=='VERB' and not objects and not any(t.i in heads for t in local):add(token,'stated_activity')
    # A shared clause/location is one semantic intention, not multiple goals.
    return [r for r in output if not any(r!=s and s['start']<=r['start'] and r['end']<=s['end'] for s in output)]

def uncovered(scopes,mentions):
    return [s for s in scopes if not any(s['start']<=m['start']<s['end'] or m['start']<=s['start'] and s['end']<=m['end'] for m in mentions)]

def proposals(evidence,registry,revoked=()):
    if not evidence:return []
    scores=evidence['context_probabilities']
    ranked=sorted((s for s in registry.situations if s.identifier in scores and s.identifier not in revoked),key=lambda s:-scores[s.identifier][1])
    return [dict(context=s.identifier,label=s.label,probabilities=list(scores[s.identifier]),authority='tentative_model_proposal',evidence_sha256=evidence['identity_sha256']) for s in ranked if scores[s.identifier][1]>scores[s.identifier][0]][:3]
