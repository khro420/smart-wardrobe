"""Post-validation propositions: grammatical scope precedes hard/soft strength."""
from app.development.mixed_wardrobe import semantic_typed_source as legacy
from app.development.mixed_wardrobe.semantic_dialogue_relations import nominal_heads,descriptors,appearance_goals,subjects,negative
from .issues import ImplementationLimit,GenuineAmbiguity

COMMANDS={'need','want','give','recommend','suggest','choose','pick','find','wear','include','avoid','prefer','love','wish','like','show'}
AXES={'colour','color','pattern','style'}

class Fragments(tuple):
    def __new__(cls,values,wishes):
        v=super().__new__(cls,values);v.wishes=wishes;return v

def garments(text,doc,*,improved=False):
    heads=nominal_heads(text,doc);goals=appearance_goals(text,doc)
    if not heads:
        from .binding import garments as old
        return Fragments(old(text,doc),[])
    coverage=[];groups=[];spans=[];wishes=[];units=[];axis_markers={}
    def cover(t,why):coverage.append(dict(start=t.idx,end=t.idx+len(t),reason=why))
    def verb(h):return next((t for t in h.ancestors if t.pos_ in ('VERB','AUX')),None)
    def candidates(v):return [h for h,_ in heads.values() if verb(h)==v]
    def resolve(token):
        node=token;seen=set();links=[];neg=False
        while node.i not in seen:
            seen.add(node.i)
            if node.i in heads:return node,links,neg
            if node.dep_ in ('amod','compound','conj'):
                node=node.head;continue
            if node.dep_ in ('acomp','attr','oprd','dobj') and node.head.pos_ in ('VERB','AUX'):
                node=node.head;continue
            if node.dep_=='nsubj' and node.head.lemma_=='be':node=node.head;continue
            if node.lemma_=='pair':
                targets=[h for h,_ in heads.values() if node in h.ancestors and heads[h.i][1][1] in ('trousers','shorts')]
                if len(targets)==1:links.append(node);return targets[0],links,neg
            if improved and node.lemma_=='label' and any(t.lemma_ in AXES for t in node.children):
                links.extend([node,*[t for t in node.children if t.lemma_ in AXES]]);node=node.head;continue
            if node.dep_=='pobj' and node.head.lemma_ in ('in','with','without'):
                links.extend([node.head]);neg|=node.head.lemma_=='without';node=node.head.head;continue
            if node.lemma_ in AXES and node.dep_=='pobj':
                links.append(node);node=node.head;continue
            if node.pos_=='ADP' and node.lemma_ in ('in','with','without'):
                links.append(node);neg|=node.lemma_=='without';node=node.head;continue
            if node.pos_ in ('VERB','AUX'):
                if node.lemma_=='be' or improved and node.lemma_=='have' and node.dep_=='relcl':
                    ns=negative(node);neg|=bool(ns);links.extend(ns)
                    if node.dep_=='relcl' and node.head.i in heads:return node.head,links,neg
                    actors=subjects(node)
                    if len(actors)==1 and actors[0].i in heads:return actors[0],links,neg
                    if len(actors)==1 and actors[0].lower_ in ('it','they'):
                        prior=[h for h,_ in heads.values() if h.i<node.i]
                        if len(prior)==1:return prior[0],links,neg
                        raise GenuineAmbiguity('garment_reference_has_multiple_antecedents')
                    markers=[t for t in node.children if t.dep_=='attr' and t.lemma_=='preference' and (any(c.lemma_=='only' for c in t.children) or improved and any(c.lemma_=='would' and c.dep_=='aux' for c in node.children))]
                    prior=[h for h,_ in heads.values() if h.i<node.i]
                    if len(actors)==1 and len(markers)==1 and len(prior)==1:
                        marker=markers[0];nodes=list(node.subtree)
                        if improved:
                            start=max((t.idx+len(t) for t in doc if t.is_punct and t.idx<actors[0].idx),default=0)
                            nodes=[t for t in nodes if t.idx>=start]
                        if all(t in (node,actors[0],marker) or t.is_punct or t.head==marker and (t.dep_=='det' or t.lemma_=='only') or improved and t.head==node and t.dep_=='aux' and t.lemma_=='would' for t in nodes):
                            axis_markers[token.i]=marker;links.extend(nodes);return prior[0],links,neg
                targets=candidates(node)
                if len(targets)==1:return targets[0],links,neg
                if len(targets)>1:raise GenuineAmbiguity('predicate_attachment_has_multiple_garments')
                same=[h for h,_ in heads.values() if any(c.lemma_=='same' for c in h.children)]
                if node.lemma_=='prefer' and len(same)==1:return same[0],links,neg
            break
        return None,links,neg
    entries={i:[] for i in heads}
    for a,b,field,value in descriptors(text,doc):
        if any(g['style_span']==[a,b] for g in goals):continue
        tokens=[t for t in doc if a<=t.idx and t.idx+len(t)<=b]
        if not tokens:continue
        target,links,neg=resolve(tokens[-1])
        # A known descriptor directly before a canonical noun is independent
        # evidence for its nominal scope when the small parser misattaches conj.
        following=[h for h,_ in heads.values() if b<=h.idx and not text[b:h.idx].strip()]
        if len(following)==1:target=following[0]
        if improved:
            prepositions=[t for t in [tokens[-1],*tokens[-1].ancestors] if t.lemma_ in ('in','with','without') and t.pos_=='ADP']
            if prepositions:
                prep=prepositions[0]
                adjacent=[h for h,_ in heads.values() if h.idx<prep.idx and not text[h.idx+len(h):prep.idx].strip()]
                if len(adjacent)==1:target=adjacent[0]
        if target is None:continue
        soft_axis=next((t for t in tokens[-1].subtree if t.lemma_=='optional' and t.head.lemma_ in AXES),None)
        trailing=next((t for t in tokens[-1].subtree if t.lemma_ in ('preferably','ideally') and t.idx>target.idx),None)
        if trailing is not None:soft_axis=trailing
        if tokens[-1].i in axis_markers:soft_axis=axis_markers[tokens[-1].i]
        owner=next((t for t in [tokens[-1],*tokens[-1].ancestors] if t.pos_ in ('VERB','AUX')),None)
        entries[target.i].append(dict(start=a,end=b,field=field,value=value,negative=neg,soft_axis=soft_axis,owner=owner))
        for t in links:cover(t,'bound_attribute_relation')
        for t in tokens:
            if t.head.lemma_ in AXES:cover(t.head,'named_attribute_axis')
        if soft_axis:
            cover(soft_axis,'explicit_optional_axis');cover(soft_axis.head,'named_attribute_axis')
    for t in doc:
        if t.lower_=='or' and t.head.i in heads:raise ImplementationLimit('cross_member_disjunction_not_supported')
    def condition_rows(h,values,include_category=True):
        role,category=heads[h.i][1]
        cats=legacy.SHIRTS if h.lower_=='shirt' else [category] if category else [c for c in legacy.CANONICAL_ENUMS['category'] if c in ('long_sleeve_top','short_sleeve_top','vest','sling')]
        out=[dict(attribute='category',operator='in',values=cats,negative=False,locations=[(h.idx,h.idx+len(h))])] if include_category else []
        if include_category and h.lower_=='jeans':out.append(dict(attribute='material',operator='contains_any',values=['denim'],negative=False,locations=[(h.idx,h.idx+len(h))]))
        axes={}
        for row in values:axes.setdefault((row['field'],row['negative']),[]).append(row)
        for (field,neg),rs in axes.items():
            vals=sorted({r['value'] for r in rs})
            if len(vals)>1:
                left=min(r['start'] for r in rs);right=max(r['end'] for r in rs)
                operators=[t for t in doc if left<t.idx<right and t.lower_=='or']
                if not operators:raise ImplementationLimit('multiple_scalar_values_need_supported_representation')
                for t in operators:cover(t,'same_attribute_or')
                for t in doc:
                    if t.lower_=='either' and t.head.idx>=left and t.head.idx<right:cover(t,'same_attribute_or')
            out.append(dict(attribute=field,operator='contains_any' if field in ('style','material') else 'is' if field.startswith('construction_') else 'in',values=vals,negative=neg,locations=[(r['start'],r['end']) for r in rs]))
        return out
    def hard(role,conditions,quantifier='exists'):
        if not conditions:return
        current=[]
        for c in conditions:
            cid=f'c{sum(len(g["conditions"]) for g in groups)+len(current)+1:02d}'
            current.append(dict(id=cid,**{k:c[k] for k in ('attribute','operator','values')}))
            spans.extend(dict(condition_id=cid,source='nlp',start=a,end=b,text=text[a:b]) for a,b in c['locations'])
        groups.append(dict(id=f'g{len(groups)+1:02d}',role=role,quantifier=quantifier,conditions=current))
    def soft(h,conditions,marker):
        if len(wishes)>=4:raise ImplementationLimit('preference_count_limit')
        source=dict(kind='nlp_dependency',normalized_text=text,marker_span=[marker.idx,marker.idx+len(marker)],garment_span=[h.idx,h.idx+len(h)])
        wishes.append(dict(id=f'w{len(wishes)+1:02d}',role=heads[h.i][1][0],quantifier='exists',source=source,predicates=[dict(id=f'p{i:02d}',**{k:c[k] for k in ('attribute','operator','values','negative')},locations=c['locations']) for i,c in enumerate(conditions,1)]))
        cover(marker,'explicit_optional_strength')
    for _,(h,(role,cat)) in sorted(heads.items()):
        v=verb(h)
        root=h if v is None else v
        markers=[t for t in root.subtree if t.lemma_ in ('preferably','ideally') and (t.head==root or t.idx<h.idx and (t.head==h or t.head in h.subtree))]
        pref=v if v is not None and v.lemma_ in ('prefer','love','wish') else None
        if v is not None and v.lemma_=='be' and any(t.lemma_=='would' for t in v.children) and any(t.lemma_ in ('nice','good') and t.dep_ in ('attr','acomp') for t in v.children):
            pref=v
            for t in v.children:
                if t.lemma_ in ('nice','good'):cover(t,'modal_preference_judgment')
        marker=pref if pref is not None else markers[0] if markers else None
        bare_ban=v is None and h.dep_=='ROOT' and any(t.lower_=='no' for t in h.children)
        nominal_request=v is None and any(t.dep_=='ROOT' and t.i in heads for t in doc)
        phrasal_exclusion=improved and v is not None and v.lemma_=='leave' and h.head==v and any(t.lower_=='out' and t.dep_ in ('prep','prt') for t in v.children)
        if marker is None and not (bare_ban or nominal_request or phrasal_exclusion) and (v is None or v.lemma_ not in COMMANDS):raise ImplementationLimit('unsupported_request_predicate')
        if v is not None:
            if v.lemma_ in ('prefer','love','wish') and (v.tag_ in ('VBD','VBN') or negative(v)):raise ImplementationLimit('negative_or_past_preference_needs_distinct_representation')
            actors=subjects(v)
            if v.lemma_ in ('need','want','wear','prefer','love','wish','like') and any(t.lower_ not in ('i','we') for t in actors):raise GenuineAmbiguity('request_actor_is_not_the_wearer')
            if v.lemma_=='like':
                if not any(t.lemma_=='would' for t in v.children):raise ImplementationLimit('bare_like_strength_unresolved')
                cover(v,'polite_request_predicate')
        values=entries[h.i]
        owners={r['owner'] for r in values if r['owner'] is not None}
        split_wishes=marker is not None and len(owners)>1 and all(t.lemma_=='prefer' for t in owners) and any(t.lemma_=='same' for t in h.children)
        cs=[] if split_wishes else condition_rows(h,values)
        if marker:
            if any(t.lower_ in ('must','shall') for t in root.children):raise ImplementationLimit('conflicting_preference_strength')
            if split_wishes:
                for owner in sorted(owners,key=lambda t:t.idx):
                    if any(t.lower_ not in ('i','we') for t in subjects(owner)):raise ImplementationLimit('another_person_preference')
                    soft(h,condition_rows(h,[r for r in values if r['owner']==owner]),owner)
                for t in h.children:
                    if t.lemma_=='same':cover(t,'explicit_same_garment_reference')
            else:soft(h,cs,marker)
            for m in markers:cover(m,'explicit_optional_strength')
        else:
            a=max((t.idx+len(t) for t in doc if t.is_punct and t.idx<h.idx),default=0)
            b=min((t.idx for t in doc if t.is_punct and t.idx>h.idx),default=len(text))
            excluded=phrasal_exclusion or v is not None and (v.lemma_=='avoid' or v.lemma_ in ('want','wear','give','choose','pick','recommend','suggest','include') and negative(v)) or any(t.lower_=='no' for t in h.children)
            if excluded:
                hard(role,cs,'none')
                if v is not None:cover(v,'explicit_garment_exclusion')
                if phrasal_exclusion:
                    for t in v.children:
                        if t.lower_=='out':cover(t,'explicit_garment_exclusion')
                for t in h.children:
                    if t.lower_=='no':cover(t,'explicit_garment_exclusion')
                for t in [h,*list(v.children if v is not None else [])]:
                    if t.dep_=='neg' or t.lower_=='no' or t==v:cover(t,'explicit_garment_exclusion')
            else:
                positive=[c for c in cs if not c['negative'] and not any(r['soft_axis'] and r['field']==c['attribute'] for r in values)]
                hard(role,positive)
                for c in cs:
                    if c['negative']:hard(role,[cs[0],c],'none')
                optional=[r for r in values if r['soft_axis']]
                if optional:soft(h,condition_rows(h,optional,False),optional[0]['soft_axis'])
        cover(h,'garment_identity')
        for r in values:coverage.append(dict(start=r['start'],end=r['end'],reason='dependency_bound_attribute'))
        if h.head.lemma_=='of' and h.head.head.lemma_=='pair':cover(h.head.head,'bounded_garment_unit')
        units.append(dict(kind='garment_proposition',start=h.idx,end=h.idx+len(h),role=role))
    # Availability hedges qualify a wish, never create a clothing requirement.
    if wishes:
        for t in doc:
            if t.lower_!='if' or t.dep_!='mark':continue
            clause=t.head;ns=list(clause.subtree)
            if clause.lemma_=='be' and any(c.lemma_ in ('available','possible') for c in clause.children) and all(n==clause or n==t or n.is_punct or n.dep_=='nsubj' and n.lower_ in (('it','one') if improved else ('it',)) or n.dep_=='acomp' and n.lemma_ in ('available','possible') for n in ns):
                for n in ns:cover(n,'optional_availability_hedge')
        for t in doc:
            if improved and t.lemma_=='too' and t.dep_=='advmod' and t.head.lemma_ in ('prefer','love','wish'):cover(t,'explicit_additive_preference')
            if improved and t.lemma_=='optional' and t.dep_=='acomp' and t.head.lemma_=='be':
                clause=t.head;nodes=list(clause.subtree)
                if any(a.dep_=='nsubj' and a.lower_ in ('it','they') for a in clause.children) and all(a==clause or a==t or a.is_punct or a.dep_=='nsubj' and a.lower_ in ('it','they') for a in nodes):
                    for a in nodes:cover(a,'explicit_optional_relaxation')
            if t.lemma_=='equally' and t.dep_=='advmod' and t.head.lemma_ in ('prefer','love','wish'):cover(t,'explicit_equal_preference_no_priority_weights')
            if t.lemma_=='also' and t.dep_=='advmod' and t.head.lemma_ in ('prefer','preferably'):cover(t,'explicit_additive_preference')
            if t.lemma_=='also' and t.dep_=='advmod' and any(s['start']<=t.head.idx<t.head.idx+len(t.head)<=s['end'] for s in coverage if s['reason']=='dependency_bound_attribute'):cover(t,'explicit_additive_preference')
            if t.lemma_=='instead' and t.dep_=='advmod' and t.head.lemma_ in ('prefer','love','wish'):cover(t,'explicit_preference_replacement_requires_parent')
    for t in doc:
        if t.lemma_=='instead' and t.dep_=='advmod' and t.head.lemma_ in COMMANDS and any(g['quantifier']=='none' for g in groups) and any(g['quantifier']=='exists' for g in groups):cover(t,'explicit_exclusion_replacement_discourse')
    for g in goals:
        a,b=g['style_span'];hard('all_selected',[dict(attribute='style',operator='contains_any',values=[g['style']],locations=[(a,b)])],'all_present')
        for field in ('style_span','predicate_span','controller_span'):
            a,b=g[field];coverage.append(dict(start=a,end=b,reason='source_bound_appearance_goal'))
    conditions=legacy.AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=groups)) if groups else None
    return Fragments((conditions,spans,None,coverage,units,[]),wishes)
