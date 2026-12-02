"""Versioned subject ownership and source-only NLI projections.

No occasion aliases, generated English, garment inference or model thresholds.
"""
import re
from . import semantic_active as previous
from .semantic_requested_actions import ADVICE,GENERIC,subjects,negative

OBJECT_CONTROL={'help','assist','ask','tell','remind','encourage','persuade','teach'}


def activity_actor(token):
    """The actor of the action itself, including participial/object control."""
    for node in [token,*token.ancestors]:
        actors=subjects(node)
        if actors:return all(t.lower_ in ('i','we') for t in actors)
        if node.pos_=='VERB' and node.dep_ in ('acl','relcl') and node.head.pos_ in ('NOUN','PROPN'):return False
        parent=node.head
        if node.dep_ in ('xcomp','advcl','ccomp') and parent.lemma_ in OBJECT_CONTROL:
            actors=[c for c in parent.children if c.dep_ in ('dobj','obj','iobj')]
            if actors:return all(t.lower_ in ('me','us','myself','ourselves') for t in actors)
    return None


def context_actor(token):
    """Participation in an event differs from performing its central action."""
    who=activity_actor(token)
    if who is False:
        for ancestor in token.ancestors:
            if ancestor.lemma_ in ('attend','join','celebrate','watch','visit') and activity_actor(ancestor) is True and not negative(ancestor):return True
    return who


def background(doc):
    """Only a separate, non-clothing third-party clause can be background.

    A coordinated positive self-owned clothing request must exist. Reported
    instructions, causation, conditional instructions and garment modifiers are
    never discarded as background.
    """
    from .semantic_typed_source import descriptor_matches
    from .semantic_model import GARMENTS
    own=[]
    for verb in doc:
        actors=subjects(verb)
        if verb.pos_!='VERB' or verb.dep_ not in ('ROOT','conj') or verb.lemma_ not in ADVICE|{'wear'} or negative(verb):continue
        if len(actors)!=1 or actors[0].lower_ not in ('i','we'):continue
        if any(t.lemma_ in GARMENTS|GENERIC for t in verb.subtree):own.append(verb)
    result=set()
    for sent in doc.sents:
        root=sent.root;actors=subjects(root)
        if root.pos_!='VERB' or len(actors)!=1 or actors[0].lower_ in ('i','we','you') or negative(root):continue
        branches=[v for v in own if v.dep_=='conj' and v.head==root]
        if not branches:continue
        keep={t.i for branch in branches for t in branch.subtree}
        nodes=[t for t in root.subtree if t.i not in keep]
        if root.lemma_ in ADVICE|{'say','tell','ask','require','insist','expect','prefer','think','believe'}:continue
        if any(t.lemma_ in GARMENTS|GENERIC or t.lower_ in ('if','unless','because','whether','must','should') for t in nodes):continue
        matches=descriptor_matches(doc.text)
        if any(any(a<=t.idx and t.idx+len(t)<=b for t in nodes) for a,b,_,_ in matches):continue
        result.update(t.i for t in nodes)
    return result


def views(doc,text,coverage):
    for root in (s.root for s in doc.sents):
        if root.lemma_ in OBJECT_CONTROL:
            other_object=any(c.dep_ in ('dobj','obj','iobj') and c.lower_ not in ('me','us','myself','ourselves') for c in root.children)
            other_subject=any(subjects(v) and any(t.lower_ not in ('i','we') for t in subjects(v)) for v in root.subtree if v!=root and v.pos_=='VERB')
            if other_object or other_subject:return [],'other_participant_activity'
    frame,reason=previous.scene(doc,text,coverage)
    if frame is None:return [],reason
    if any(t.pos_=='VERB' and t.dep_ in ('acl','relcl') and context_actor(t) is False for t in doc if t.i in frame['token_indices']):return [],'other_participant_activity'
    indices=set(frame['token_indices'])
    # An AND attached to the activity can introduce an excluded clothing
    # request. It has grammatical scope, not an incomplete NLI premise.
    for t in doc:
        if t.i not in indices or t.dep_!='cc':continue
        if any(c.dep_=='conj' and c.pos_=='VERB' and c.lemma_ in ADVICE and c.i not in indices for c in t.head.children):indices.remove(t.i)
    result=[]
    def add(kind,ids):
        if not ids:return
        chars=[' ']*len(text)
        for i in ids:
            t=doc[i];chars[t.idx:t.idx+len(t)]=text[t.idx:t.idx+len(t)]
        # Collapse projection gaps only; never replace source vocabulary.
        premise=re.sub(r'\s+',' ',''.join(chars)).strip()
        if not premise or any(v['premise']==premise for v in result):return
        result.append(dict(kind=kind,premise=premise,token_indices=sorted(ids),
            source_spans=[[doc[i].idx,doc[i].idx+len(doc[i])] for i in sorted(ids)]))
    add('complete_activity',indices)
    companions=set()
    for t in doc:
        if t.i in indices and t.dep_=='prep' and t.lemma_=='with' and any(c.dep_=='pobj' and c.lemma_ in ('friend','pal','mate','buddy','colleague','classmate','partner','family') for c in t.children):
            companions.update(x.i for x in t.subtree)
    core=indices-companions
    if companions:add('activity_without_companion',core)
    root=next((t for t in doc if t.dep_=='ROOT' and t.i in core),None)
    if root is not None and root.lemma_ in ('go','head','come','leave'):
        purposes=[t for t in root.children if t.dep_ in ('xcomp','advcl') and t.pos_=='VERB' and t.i in core and activity_actor(t) is True]
        if len(purposes)==1:
            ids={t.i for t in purposes[0].subtree}&core
            outside=[doc[i] for i in core-ids if doc[i]!=root and not doc[i].is_punct
                and doc[i].pos_ not in ('PRON','AUX','DET','PART','ADP','CCONJ') and doc[i].dep_!='prt']
            if not outside:add('explicit_activity_purpose',ids)
    return result,reason
