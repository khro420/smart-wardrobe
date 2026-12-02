"""Compose existing outfit-style and nominal-exclusion conditions independently."""
from . import semantic_dialogue_relations as previous,semantic_typed_source as legacy
from .semantic_unified_fragments import head_for,OUTFITS
from .semantic_requested_actions import subjects,negative,ADVICE


def garments(text,doc):
    styles=[];exclusions=[]
    for a,b,field,value in legacy.descriptor_matches(text):
        if field!='style':continue
        head=head_for(doc,a,b)
        if head is None or head.lower_ not in OUTFITS:continue
        verb=head.head
        if head.dep_ not in ('dobj','obj') or verb.lemma_ not in ADVICE|{'like','show'} or negative(verb):continue
        actors=subjects(verb)
        if verb.lemma_ in ('need','want','like') and (len(actors)!=1 or actors[0].lower_ not in ('i','we')):continue
        if verb.lemma_=='like' and not any(t.dep_=='aux' and t.lemma_=='would' for t in verb.children):continue
        if any(t.lower_ not in ('i','we','you') for t in actors):continue
        parts=[p for p in doc if p.dep_=='prep' and p.lemma_=='without' and p.head in (head,verb)]
        for prep in parts:
            targets=[c for c in prep.children if c.dep_=='pobj' and c.lower_ in legacy.NOUNS]
            if len(targets)!=1:continue
            nodes=list(prep.subtree)
            if any(t.pos_ in ('VERB','AUX') or t.lower_ in ('or','either','if','unless') for t in nodes):continue
            exclusions.append((min(t.idx for t in nodes),max(t.idx+len(t) for t in nodes)))
        if parts:styles.append((a,b,value,head))
    if not styles or not exclusions:return previous.garments(text,doc)
    if len(styles)!=1:legacy.refuse('semantic_style_scope_unavailable')
    a,b,value,head=styles[0];work=list(text)
    for x,y in [(a,b),*exclusions]:work[x:y]=' '*(y-x)
    base=previous.garments(''.join(work),doc)
    hard,spans,optional,coverage,units,coarse=base
    groups=[];new_spans=[]
    def append(data,refs):
        for group in data:
            item={**group,'id':f'g{len(groups)+1:02d}','conditions':[]}
            for condition in group['conditions']:
                cid=f'c{sum(len(g["conditions"]) for g in groups)+len(item["conditions"])+1:02d}'
                item['conditions'].append({**condition,'id':cid})
                new_spans.extend({**s,'condition_id':cid} for s in refs if s['condition_id']==condition['id'])
            groups.append(item)
    append([{'id':'g01','role':'all_selected','quantifier':'all_present','conditions':[{'id':'c01','attribute':'style','operator':'contains_any','values':[value]}]}],
        [{'condition_id':'c01','source':'nlp','start':a,'end':b,'text':text[a:b]}])
    if hard:append(hard.to_dict()['groups'],spans)
    for x,y in sorted(set(exclusions)):
        isolated=' '*x+text[x:y]+' '*(len(text)-y)
        h,s,o,c,u,k=legacy.garments(isolated,doc)
        if h is None or o or k or any(g['quantifier']!='none' for g in h.to_dict()['groups']):legacy.refuse('semantic_modifier_scope')
        append(h.to_dict()['groups'],s);coverage.extend(c)
        coverage.append(dict(start=x,end=y,reason='independently_bound_nominal_exclusion'))
    coverage.extend([dict(start=a,end=b,reason='explicit_outfit_style'),dict(start=head.idx,end=head.idx+len(head),reason='explicit_attribute_target')])
    units.append(dict(kind='outfit_style_with_independent_exclusion',start=a,end=b))
    return legacy.AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=groups)),new_spans,optional,coverage,units,coarse
