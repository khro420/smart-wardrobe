"""Bounded dependency relations; no new vocabulary, wardrobe facts or policy."""
from . import semantic_appearance_fragments as parent
from .semantic_requested_actions import subjects, negative
legacy=parent.legacy


def attribute_target(token):
    node=token;seen=set()
    while node not in seen:
        seen.add(node)
        if node.dep_ in ('conj','compound') and node.head!=node:
            node=node.head;continue
        if node.dep_=='amod' and node.head.lower_ in legacy.NOUNS:return node.head
        if node.dep_ in ('acomp','attr') and node.head.lemma_=='be' and node.head.dep_=='relcl' and node.head.head.lower_ in legacy.NOUNS:return node.head.head
        return None


def garments(text,doc):
    # The legacy splitter treats every "and" as a new garment clause. Only
    # adjective coordination with one proven target and distinct attributes
    # may suppress that boundary. Character offsets and descriptor text stay
    # unchanged. Colour AND is never silently converted into colour OR.
    matches=legacy.descriptor_matches(text);masked=list(text);extra=[]
    def fields(token):return {field for a,b,field,value in matches if a<=token.idx and token.idx+len(token)<=b}
    for link in doc:
        if link.lower_!='and' or link.dep_!='cc' or link.head.pos_!='ADJ':continue
        left=link.head;right=[t for t in left.children if t.dep_=='conj' and t.idx>link.idx]
        target=attribute_target(left)
        if target is None or len(right)!=1 or right[0].pos_!='ADJ' or attribute_target(right[0])!=target:continue
        a,b=fields(left),fields(right[0])
        if len(a)!=1 or len(b)!=1 or a==b:continue
        nodes=list(left.subtree)
        if any(t.lower_ in ('or','either','both','not','never') or t.dep_=='neg' for t in nodes):continue
        for i in range(link.idx,link.idx+len(link)):masked[i]=' '
        extra.append({'start':link.idx,'end':link.idx+len(link),'reason':'same_member_attribute_conjunction'})
    hard,spans,optional,coverage,units,coarse=parent.garments(''.join(masked),doc)
    coverage.extend(extra)
    groups=hard.to_dict()['groups'] if hard else []
    for token in doc:
        if token.lower_!='instead' or token.dep_!='advmod':continue
        verb=token.head
        if verb.lemma_ not in ('give','recommend','suggest','choose','pick','want','need') or verb.dep_ not in ('ROOT','conj') or negative(verb):continue
        if any(t.lower_ not in ('i','we','you') for t in subjects(verb)):continue
        if token.i+1<len(doc) and doc[token.i+1].lower_=='of':continue
        objects=[t for t in verb.children if t.dep_ in ('dobj','obj') and t.lower_ in legacy.NOUNS]
        if len(objects)!=1:continue
        obj=objects[0]
        positive=[g for g in groups if g['quantifier']=='exists' and any(s['condition_id'] in {c['id'] for c in g['conditions']} and s['start']<=obj.idx< s['end'] for s in spans)]
        exclusions=[u for u in units if u.get('negative_command') and u['end']<=verb.idx]
        if len(positive)!=1 or not any(g['quantifier']=='none' and g['role']==positive[0]['role'] and any(u['negative_command']['group_id']==g['id'] for u in exclusions) for g in groups):continue
        coverage.append({'start':token.idx,'end':token.idx+len(token),'reason':'explicit_exclusion_replacement_discourse'})
    return hard,spans,optional,coverage,units,coarse


def occasion_links(doc,context,anchors,hard_spans,optional):
    """An if-clause can scope the requested occasion, never a garment rule."""
    if context=='none':return []
    result=[]
    for marker in doc:
        if marker.lower_!='if' or marker.dep_!='mark':continue
        activity=marker.head;command=activity.head
        if activity.dep_!='advcl' or activity.pos_!='VERB' or command.dep_!='ROOT' or command.lemma_ not in ('suggest','recommend','give','choose','pick','want','need'):continue
        actors=subjects(activity)
        if len(actors)!=1 or actors[0].lower_ not in ('i','we') or negative(activity):continue
        if any(t.lower_ not in ('i','we','you') for t in subjects(command)):continue
        if not any(t.dep_ in ('dobj','obj') and t.lower_ in ('outfit','clothes','clothing',*legacy.NOUNS) for t in command.children):continue
        nodes=list(activity.subtree)
        if not anchors or not all(t in nodes for t in anchors):continue
        if any(t.lower_ in ('unless','whether','might','may','maybe','perhaps','possibly') or t.dep_=='aux' and t.lemma_ in ('could','would','should','must','can') for t in nodes):continue
        if any(t!=marker and t.lower_=='if' for t in nodes):continue
        # Clothes in the conditional clause must not acquire unconditional
        # hard/optional meaning merely because its event head is understood.
        if any(t.lower_ in legacy.NOUNS for t in nodes):continue
        if any(s['start']<=t.idx<s['end'] for t in nodes for s in hard_spans):continue
        if optional and legacy.SOFT.search(' '.join(t.text for t in nodes)):continue
        result.append({'start':marker.idx,'end':marker.idx+len(marker),'reason':'conditional_requested_occasion',
            'kind':'conditional_occasion','context':context,'predicate_span':[activity.idx,activity.idx+len(activity)]})
    return result
