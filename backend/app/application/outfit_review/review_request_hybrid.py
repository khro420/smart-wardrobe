"""One reviewer request: semantic appearance queries + strict source conditions.

No appearance vocabulary coverage whitelist. Semantic queries cannot own a
requirement, exception, modifier, target, member scope, role or keep restriction.
Those meanings have independent source-bound representations or clarification.
The Assistant's compiler and all historical readers remain unchanged.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from . import review_request_v12 as prior,review_request_candidate as strict,review_request as base
from . import review_intent_semantics as semantics

VERSION=prior.VERSION
digest=base.digest
AXES={'colour':'colour_coordination','color':'colour_coordination','hue':'colour_coordination','shade':'colour_coordination',
      'style':'style_relationship','pattern':'pattern_relationship','print':'pattern_relationship','layer':'layering_relationship','layering':'layering_relationship'}
WHOLE={'outfit','clothes','clothe','clothing','combination','piece','garment','look','appearance','ensemble'}
OBLIGATION={'need','require','must','shall','avoid','prefer','ideally','optional','rather','without','except','neither','every','all','forbid','prohibit','ban'}
UNSUPPORTED={'material','fabric','cotton','silk','wool','comfort','comfortable','grip','protection','certification','waterproof','measurement','body','weather','temperature','performance','fit','silhouette','brand','size','injury'}
IMPROVE={'improve','improvement','change','reconsider','adjust','refine','enhance','suggestion','advice','suggest'}


def validate(value,sources):
    prior.validate(value,sources)
    for key in ('comparison_scopes','restrictions','semantic_evidence','evidence_constraints'):
        for row in value.get(key,[]):
            s=row['source'];raw=sources[s['field']]
            if not 0<=s['start']<s['end']<=len(raw) or raw[s['start']:s['end']]!=s['text']:raise ValueError('Semantic source binding changed')
    def nested(node):
        if isinstance(node,dict):
            if {'field','start','end','text'}<=set(node):
                raw=sources.get(node['field'])
                if raw is None or type(node['start']) is not int or type(node['end']) is not int or not 0<=node['start']<node['end']<=len(raw) or raw[node['start']:node['end']]!=node['text']:raise ValueError('Nested semantic source changed')
            for child in node.values():nested(child)
        elif isinstance(node,list):
            for child in node:nested(child)
    # Compiler-local normalized spans carry no field and keep their original
    # compiler validation; reviewer-owned references always carry a field.
    for key in ('comparison_scopes','restrictions','appearance_targets','evidence_constraints'):nested(value.get(key,[]))
    for row in value.get('semantic_evidence',[]):
        prediction=row['prediction']
        if prediction['source']!=row['source']['text'] or prediction['source_sha256']!=digest(prediction['source']) or prediction['hypotheses_sha256']!=digest(semantics.HYPOTHESES):raise ValueError('Semantic prediction binding changed')
    return value


def _nodes(token):
    seen=[]
    while token.head!=token and token.head not in seen:seen.append(token.head);token=token.head
    return seen


def _units(raw,doc):
    """Finite/imperative conjuncts and semicolons; preserve attribute AND/OR.

    Quoted/hypothetical text remains in strict scope. A dependent keep clause
    stays related to its parent rather than being treated as a new occasion.
    """
    result=[]
    for sentence in doc.sents:
        tokens=list(sentence);a=min(t.idx for t in tokens);b=max(t.idx+len(t) for t in tokens)
        quoted=any(t.text in ('"','\u201c','\u201d') for t in tokens)
        conditional=any(t.lower_ in ('if','unless') for t in tokens)
        if quoted or conditional:result.append((a,b,'clause'));continue
        cuts={t.idx+len(t) for t in tokens if t.text==';'}
        for t in tokens:
            if t.dep_=='conj' and t.pos_ in ('VERB','AUX') and not(t.lemma_=='require' and any(c.dep_=='neg' for c in t.children)):
                branch=list(t.subtree);start=min(x.idx for x in branch)
                if start>a and (any(c.dep_ in ('nsubj','csubj') for c in t.children) or t.tag_ in ('VB','VBP')):cuts.add(start)
        bounds=[a,*sorted(c for c in cuts if a<c<b),b]
        for left,right in zip(bounds,bounds[1:]):
            # Link tokens have no independent clothing meaning; retain their
            # location in the original source rather than regenerate English.
            selected=[t for t in tokens if left<=t.idx<right]
            while selected and (selected[0].is_punct or selected[0].lower_ in ('and','but')):selected.pop(0)
            while selected and (selected[-1].text in (',',';') or selected[-1].lower_ in ('and','but')):selected.pop()
            if not selected:continue
            left=selected[0].idx;right=selected[-1].idx+len(selected[-1])
            keep=[t for t in selected if t.lemma_=='keep' and t.dep_=='advcl']
            if len(keep)==1:
                branch=[t for t in keep[0].subtree if left<=t.idx<right];start=min(t.idx for t in branch)
                before=raw[left:start].rstrip(' ,')
                if before:result.append((left,left+len(before),'clause'))
                result.append((start,right,'keep'));continue
            result.append((left,right,'clause'))
    return result


def _selectors(raw,doc):
    from typing import get_args
    from .observation_v11 import Category
    from app.application.nlp.compositional_request_v1 import NOUNS
    categories=set(get_args(Category))
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    descriptors=descriptor_matches(raw)
    rows=[]
    import re
    ranges=[]
    for category in sorted(categories):
        if '_' not in category:continue
        pattern=r'(?<!\w)'+r'[- ]+'.join(re.escape(s) for s in category.split('_'))+r'(s)?(?!\w)'
        for match in re.finditer(pattern,raw,re.I):
            rows.append(dict(role='unknown',category=category,start=match.start(),end=match.end(),text=match.group(),plural=bool(match.group(1)),reference_attributes=[]));ranges.append(match.span())
    for t in doc:
        if any(a<=t.idx<t.idx+len(t)<=b for a,b in ranges):continue
        if t.pos_ not in ('NOUN','PROPN') or t.lower_ in WHOLE:continue
        name=t.lower_;lemma=t.lemma_.lower()
        if name in ('top','tops','bottom','bottoms'):
            selector=dict(role='upper' if name.startswith('top') else 'lower',category=None)
        elif name in categories or lemma in categories:
            category=name if name in categories else lemma
            selector=dict(role=NOUNS.get(name,NOUNS.get(lemma,('unknown',None)))[0],category=category)
        elif name in NOUNS:
            role,category=NOUNS[name]
            if category not in categories:continue  # No speculative taxonomy bridge.
            selector=dict(role=role,category=category)
        else:continue
        selector.update(start=t.idx,end=t.idx+len(t),text=t.text,plural=t.tag_=='NNS')
        modifier_indices={c.i for c in t.children if c.dep_ in ('amod','compound')}
        selector['reference_attributes']=[dict(attribute=f,value=v.replace(' ','_'),start=a,end=b,text=raw[a:b]) for a,b,f,v in descriptors if any(c.i in modifier_indices and a<=c.idx<c.idx+len(c)<=b for c in doc)]
        rows.append(selector)
    return rows


def _targets(raw,doc):
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    rows=[];tokens=list(doc)
    styles=[(a,b,v.replace(' ','_')) for a,b,f,v in descriptor_matches(raw) if f=='style']
    for t in tokens:
        direction=next((c.lower_ for c in t.children if c.lower_ in ('more','less')),None)
        if direction is None and t.tag_=='JJR':direction='more'
        if direction is None:continue
        found=next(((a,b,v) for a,b,v in styles if a<=t.idx<t.idx+len(t)<=b),None)
        if found:value=found[2];kind='style'
        elif len(base.style_descriptors(t.lemma_))==1:value=base.style_descriptors(t.lemma_)[0][2];kind='style'
        elif t.lemma_ in ('coordinated','coordinate','cohesive','busy','professional','relaxed'):
            value=t.lower_;kind='pattern' if value=='busy' else 'professional' if value=='professional' else 'coordination' if value in ('coordinated','coordinate','cohesive') else 'relative_description'
        else:continue
        rows.append(dict(style=value if kind=='style' else None,value=value,direction=direction,kind=kind,mandatory=False,start=found[0] if found else t.idx,end=found[1] if found else t.idx+len(t)))
    return rows


def _strict_signal(doc,field,raw=''):
    tokens=list(doc);words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens}
    if field=='requirements':return True
    if words & {'if','unless','except','either','neither','no','not',"n't",'cannot'} or lemmas & (OBLIGATION-{'all','every'}):return True
    if lemmas & {'like','want'} and strict._first_person(next(iter(doc.sents)).root):
        # Do not turn a recorded preference into an appearance question.
        if not _targets(raw,doc):return True
    # should in an improvement question is advice, not a garment obligation.
    if 'should' in words and not any(t.lemma_ in IMPROVE for t in tokens):return True
    return any(t.lemma_=='have' and any(c.dep_=='xcomp' and c.lemma_=='be' for c in t.children) for t in tokens)


def _narrow_query(doc):
    tokens=list(doc)
    attribute_question=any(t.lower_ in ('what','which') and t.head.lemma_.lower() in AXES for t in tokens)
    member_question=any(t.lower_=='which' and t.head.lemma_ in WHOLE|{'item'} for t in tokens) and any(t.lemma_=='have' and any(c.dep_ in ('dobj','obj') for c in t.children) for t in tokens)
    return attribute_question or member_question


def _query(raw,doc,classifier,event_verified=False):
    tokens=list(doc);words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens}
    if any(t.text in ('"','\u201c','\u201d') for t in tokens):return None
    if lemmas & (UNSUPPORTED-({'fit'} if event_verified else set())):return None
    if words & {'or','either','neither','no','not',"n't",'except','unless','if'}:return None
    targets=_targets(raw,doc);selectors=_selectors(raw,doc)
    axes={AXES[t.lemma_.lower()] for t in tokens if t.lemma_.lower() in AXES}
    if event_verified:axes.add('occasion_appearance')
    if words & {'plain','patterned'}:axes.add('pattern_relationship')
    if len(selectors)>=2 and words & {'over','under'}:axes.add('layering_relationship')
    referent=bool(lemmas & WHOLE or words & {'this','these','it'} or selectors or axes)
    if not referent:return None
    # A request to identify an attribute/member is not a compatibility judgment.
    # The question's grammatical slot supplies that distinction, independently
    # of NLI's tendency to entail broad appearance descriptions.
    if _narrow_query(doc):return None
    # Constraints are never made optional by a successful semantic prediction.
    if _strict_signal(doc,'goal',raw):return None
    root=next(iter(doc.sents)).root
    subjects=[t.i for t in root.children if t.dep_ in ('nsubj','nsubjpass')]
    question=any(t.text=='?' or t.lower_ in ('how','what','which','whether') for t in tokens) or any(t.pos_=='AUX' and (t.i==tokens[0].i or subjects and t.i<min(subjects)) for t in tokens) or root.pos_=='NOUN' and root.lemma_ in AXES
    command=root.lemma_ in ('check','review','assess','evaluate','compare','help','suggest','improve','change','make','want','like','dress','look')
    if not(question or command or root.lemma_ in base.REVIEW):return None
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    if any(field!='style' and any(a<=t.idx<t.idx+len(t)<=b and t.dep_ in ('acomp','attr','oprd') for t in tokens) for a,b,field,v in descriptor_matches(raw)):
        return None  # A property-presence question is not colour coordination.
    if not targets and question:
        for a,b,style in base.style_descriptors(raw):
            if any(a<=t.idx<t.idx+len(t)<=b and t.dep_ in ('acomp','attr','oprd') for t in tokens):
                targets.append(dict(style=style,value=style,direction='absolute',kind='style',mandatory=False,query=True,start=a,end=b));axes.add('style_relationship')
    evidence=classifier(raw)
    if evidence.get('source')!=raw or evidence.get('source_sha256')!=digest(raw) or evidence.get('hypotheses_sha256')!=digest(semantics.HYPOTHESES):raise ValueError('Appearance model source or hypothesis identity changed')
    supported=set(evidence.get('entailed',[])) & set(semantics.HYPOTHESES)-{'unsupported','purchase'}
    # An explicit axis is a source witness even when question entailment is
    # neutral; it cannot grant authority to an unrelated assistant action.
    if not supported and not((axes or targets) and (question or command)):return None
    if any(t.lemma_ in ('buy','purchase','order','email','send','delete') and t.pos_=='VERB' for t in tokens):return None
    kinds=set(axes)
    if targets and any(t['direction']!='absolute' for t in targets):
        kinds.update(('coordination_improvement' if all(t['kind'] in ('coordination','pattern') for t in targets) else 'style_transformation','improvement'))
    elif lemmas & IMPROVE or 'wrong' in words or 'which' in words and selectors or 'which' in words and lemmas & {'item','part','piece'}:kinds.add('improvement')
    if not kinds:kinds.add('general_appearance')
    # A bare comparative/degree question cannot establish its missing reference.
    if not event_verified and not targets and any(t.tag_ in ('JJR','RBR') or t.lower_=='too' for t in tokens) and not kinds & {'colour_coordination','style_relationship','pattern_relationship','improvement'}:return None
    order=None
    if 'layering_relationship' in kinds:
        for token in tokens:
            left=[s for s in selectors if s['end']<=token.idx];right=[s for s in selectors if s['start']>=token.idx+len(token)]
            if token.lower_ in ('over','under') and left and right:
                pair=(max(left,key=lambda s:s['end']),min(right,key=lambda s:s['start']))
                order=dict(over=pair[0] if token.lower_=='over' else pair[1],under=pair[1] if token.lower_=='over' else pair[0],operator=dict(start=token.idx,end=token.idx+len(token),text=token.text));break
    return dict(kinds=sorted(kinds),targets=targets,selectors=selectors,evidence=evidence,requested_layer_order=order)


def interpret(goal,occasion,requirements,*,parser=None,compiler=None,occasion_reader=None,proposal_reader=None,classifier=None):
    supplied=parser is not None
    parser=parser or base.parse;compiler=compiler or base.compile_clause;occasion_reader=occasion_reader or base.activity
    proposal_reader=proposal_reader or strict.context_proposal;classifier=classifier or semantics.classify
    cache={}
    def syntax(raw):
        if raw not in cache:cache[raw]=parser(raw)
        return cache[raw]
    sources=dict(goal=goal,occasion=occasion,requirements=requirements)
    result=dict(version=VERSION,sources=sources,intents=[],clauses=[],occasions=[],unresolved=[],appearance_targets=[],segments=[],comparison_scopes=[],restrictions=[],evidence_constraints=[],semantic_evidence=[],fully_interpreted=False,
                adapter_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),syntax_identity=dict(retained_parser_control=True) if supplied else __import__('app.development.mixed_wardrobe.semantic_model',fromlist=['identity']).identity())
    def span(field,a,b):return dict(field=field,start=a,end=b,text=sources[field][a:b])
    def selector_sources(rows,field,offset):
        result=deepcopy(rows)
        for r in result:
            r['source']=span(field,offset+r.pop('start'),offset+r.pop('end'))
            for attribute in r.get('reference_attributes',[]):attribute['source']=span(field,offset+attribute.pop('start'),offset+attribute.pop('end'))
        return result
    def unresolved(s,reason):result['unresolved'].append(dict(source=deepcopy(s),reason=reason))
    def merge(value,field,offset):
        for key in ('intents','clauses','occasions','unresolved','appearance_targets'):
            for row in deepcopy(value.get(key,[])):
                s=row['source'];row['source']=span(field,offset+s['start'],offset+s['end']);result[key].append(row)
    for field,raw in sources.items():
        if not raw.strip():continue
        if len(raw)>3000:unresolved(span(field,0,len(raw)),'Describe a shorter request without dropping conditions');continue
        if field=='occasion':
            try:event=_event(raw,syntax(raw),occasion_reader,proposal_reader);result['occasions'].append(dict(source=span(field,0,len(raw)),interpretation=event))
            except ValueError:unresolved(span(field,0,len(raw)),'Clarify the activity and your role; no dress code was inferred')
            continue
        try:units=_units(raw,syntax(raw))
        except ValueError:unresolved(span(field,0,len(raw)),'Local language interpretation unavailable');continue
        for a,b,kind in units:
            text=raw[a:b];s=span(field,a,b);result['segments'].append(dict(source=s,meaning=kind));doc=syntax(text)
            if field=='goal' and _narrow_query(doc):
                unresolved(s,'This asks to identify a particular attribute or garment, rather than compare outfit coordination. Clarify whether you want a clothing-detail lookup or an appearance comparison.');continue
            restraint=_evidence_restraint(doc)
            if restraint:
                result['evidence_constraints'].append(dict(source=s,kind=restraint));continue
            root=next(iter(doc.sents)).root
            if kind=='keep' or root.lemma_=='keep' and not strict._subject(root):
                selectors=_selectors(text,doc)
                safe=bool(selectors) and not any(t.dep_ in ('oprd','acomp') or t.lower_ in ('not','unless','except','or') for t in doc)
                from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
                attributes=[dict(attribute=f,value=v.replace(' ','_'),source=span(field,a+start,a+end)) for start,end,f,v in descriptor_matches(text)]
                result['restrictions'].append(dict(source=s,kind='keep_garment',selectors=selector_sources(selectors,field,a),reference_attributes=attributes if len(selectors)==1 else [],state='pending_inventory_binding' if safe else 'unresolved'))
                if not safe:unresolved(s,'Clarify which garment must remain unchanged and what changes are forbidden')
                continue
            if not _strict_signal(doc,field,text):
                # Interpret an event adjunct independently, without requiring
                # the entire harmless query wrapper to satisfy a word whitelist.
                events=[];excluded=set()
                for t in doc:
                    direct=t.dep_ in ('dobj','obj') and t.head.lemma_ in ('suit','fit','suitable','appropriate') and t.lemma_ not in WHOLE and t.lemma_ not in AXES
                    if not direct and (t.dep_!='prep' or t.lower_ not in ('for','at','to')):continue
                    if any(p.lemma_ in ('buy','purchase','order') for p in (t.head,*_nodes(t))):continue
                    children=[t] if direct else [c for c in t.children if c.dep_ in ('pobj','pcomp')]
                    if len(children)!=1:continue
                    branch=list(children[0].subtree);start=min(c.idx for c in branch);end=max(c.idx+len(c) for c in branch)
                    if end>len(text):continue
                    try:event=_event(text[start:end],syntax(text[start:end]),occasion_reader,proposal_reader)
                    except ValueError:continue
                    events.append((start,end,event));excluded.update(t.i for t in branch);excluded.add(t.i)
                    break
                if excluded:
                    class View(list):pass
                    view=View(t for t in doc if t.i not in excluded);view.sents=doc.sents
                    query=_query(text,view,classifier,event_verified=True)
                else:query=_query(text,doc,classifier)
                if query:
                    kinds=query['kinds'];kinds=['occasion_appearance' if k=='general_appearance' and events else k for k in kinds]
                    result['intents'].extend(dict(kind=k,covered=True,source=s) for k in kinds)
                    for target in query['targets']:
                        target['scope']=dict(kind='members' if query['selectors'] else 'whole_outfit',selectors=selector_sources(query['selectors'],field,a))
                        target['source']=span(field,a+target.pop('start'),a+target.pop('end'));result['appearance_targets'].append(target)
                    order=query.get('requested_layer_order')
                    if order:order=dict(over=selector_sources([order['over']],field,a)[0],under=selector_sources([order['under']],field,a)[0],operator=span(field,a+order['operator']['start'],a+order['operator']['end']))
                    result['comparison_scopes'].append(dict(source=s,kinds=kinds,kind='selected_members' if query['selectors'] else 'whole_outfit',selectors=selector_sources(query['selectors'],field,a),requested_layer_order=order))
                    result['semantic_evidence'].append(dict(source=s,prediction=query['evidence'],interpretation='NLI_support_with_independent_source_scope'))
                    for start,end,event in events:result['occasions'].append(dict(source=span(field,a+start,a+end),interpretation=event))
                    continue
                # An explicit activity declaration is not a clothing command.
                root=next(iter(doc.sents)).root
                if strict._first_person(root) and root.lemma_ not in base.REVIEW|{'need','want','require','prefer','like'}:
                    try:
                        event=_event(text,doc,occasion_reader,proposal_reader)
                        if event['context']=='review.general_activity':raise ValueError('Unverified broad activity')
                        result['occasions'].append(dict(source=s,interpretation=event));result['intents'].append(dict(kind='occasion_appearance',covered=True,source=s));continue
                    except ValueError:pass
            # Exact typed text, not semantic paraphrase, owns all obligations.
            old=prior.interpret(text if field=='goal' else '','',text if field=='requirements' else '',parser=syntax,compiler=compiler,occasion_reader=occasion_reader,proposal_reader=proposal_reader)
            if old['unresolved']:
                additional=_logical_condition(text,doc)
                if additional:
                    local=dict(field=field,start=0,end=len(text),text=text)
                    old=dict(intents=[dict(kind='clothing_requirement',covered=True,source=local)],clauses=[dict(source=local,document=additional,optional=False)],unresolved=[])
            merge(old,field,a)
    # Never use a broad domain as proof that a meaningful named event/role was
    # resolved. Keep independently supported findings beside its clarification.
    for row in result['occasions']:
        if row['interpretation']['context']=='review.general_activity':unresolved(row['source'],'The specific activity remains unverified; clarify it before relying on occasion suitability')
        event_doc=syntax(row['source']['text'])
        institutional=any(t.lemma_ in ('university','academic') and t.dep_ in ('compound','amod') and t.head.pos_=='NOUN' for t in event_doc)
        if institutional and row['interpretation']['context']=='review.social_activity':
            row['interpretation_uncertain']=True
            unresolved(row['source'],'The institution-qualified event could not be resolved reliably. Is this an educational event or a social gathering? Your stated attendance role is retained.')
    from .activity_occasion import PLANNING,SPEECH
    signatures=set()
    for event in result['occasions']:
        meaning=event['interpretation'];context=meaning['context'];signature=()
        if context.startswith('review.'):
            raw_activity=(meaning.get('activity') or {}).get('text',event['source']['text'])
            signature=tuple(t.lemma_.lower() for t in syntax(raw_activity) if t.pos_ in ('NOUN','PROPN','VERB') and t.lemma_ not in PLANNING|SPEECH|WHOLE|{'be'})
        signatures.add((context,meaning['role'],signature))
    if len(signatures)>1:unresolved(span('goal',0,len(goal)),'Different activities or roles are stated; clarify which occasion should be assessed')
    if result['occasions']:
        for row in result['intents']:
            if row['kind']=='general_appearance':row['kind']='occasion_appearance'
    groups=[(row,g) for row in result['clauses'] for g in (row['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]
    canonical=lambda p:(p['attribute'],p['operator'],tuple(sorted(v.replace(' ','_') for v in p['values'])))
    for i,(clause,group) in enumerate(groups):
        for _,earlier in groups[:i]:
            if group['role']==earlier['role'] and sorted(map(canonical,group['conditions']))==sorted(map(canonical,earlier['conditions'])) and {group['quantifier'],earlier['quantifier']}=={'exists','none'}:
                unresolved(clause['source'],'The same mandatory garment condition is both required and prohibited; clarify which applies')
    for clause in result['clauses']:
        wish=clause['document'].get('optional')
        if not wish:continue
        for _,group in groups:
            if group['role']!=wish['role'] or group['quantifier']!='exists':continue
            if any(p['attribute'] in ('primary_colour','sleeve_length') and p['attribute']==q['attribute'] and not set(p['values']) & set(q['values']) for p in group['conditions'] for q in wish.get('predicates',[])):
                unresolved(clause['source'],'An optional attribute contradicts the mandatory condition for the same garment; clarify which meaning you intend')
    seen=set();unique=[]
    for row in result['unresolved']:
        key=(digest(row['source']),row['reason'])
        if key not in seen:seen.add(key);unique.append(row)
    result['unresolved']=unique
    _semantic_postconditions(result,syntax)
    result['fully_interpreted']=not result['unresolved'];result['identity_sha256']=digest(result)
    return validate(result,sources)


def _semantic_postconditions(result,syntax):
    """Safety-only postconditions shared by flexible and strict reviewer paths.

    Exposed final acceptance failures motivate these general guards. Their
    regression results are not a new fresh acceptance measurement.
    """
    def refuse(source,reason):
        row=dict(source=deepcopy(source),reason=reason)
        if row not in result['unresolved']:result['unresolved'].append(row)
    # A required subset cannot coexist with a prohibition of its superset.
    # No taxonomy or fashion inference: literal predicate-set implication only.
    groups=[(c,g) for c in result['clauses'] for g in (c['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]
    def implies(narrow,broad):
        def operator(p):
            return 'membership' if p['operator'] in ('in','contains_any') and p['attribute'] in ('style','pattern','sleeve_length','primary_colour','category') else p['operator']
        for predicate in broad['conditions']:
            equivalents=[p for p in narrow['conditions'] if p['attribute']==predicate['attribute'] and operator(p)==operator(predicate) and set(p['values'])<=set(predicate['values'])]
            if not equivalents:return False
        return True
    for required,positive in groups:
        if positive['quantifier']!='exists':continue
        for prohibition,negative in groups:
            if negative['quantifier']=='none' and positive['role']==negative['role'] and implies(positive,negative):
                refuse(prohibition['source'],'A mandatory garment condition requires an item that another mandatory condition prohibits. Both conditions remain recorded; clarify which applies.')
    targets=result.get('appearance_targets',[])
    for i,left in enumerate(targets):
        for right in targets[:i]:
            if (left.get('style') or left.get('value'))==(right.get('style') or right.get('value')) and left.get('scope')==right.get('scope') and {left['direction'],right['direction']}=={'more','less'}:
                refuse(left['source'],'The same appearance target is requested in opposite directions for the same scope. Clarify which direction you intend; both targets are retained.')
    for event in result['occasions']:
        meaning=event['interpretation'];doc=syntax(event['source']['text'])
        lemmas={t.lemma_ for t in doc}
        if meaning['context']=='social.cafe_meetup' and 'coffee' in lemmas and 'cafe' not in lemmas:
            event['interpretation_uncertain']=True
            event['unverified_context']=meaning
            # Keep the source and role, but withdraw an ungrounded venue claim.
            projected=dict(version='outfit-review-occasion-1.0.0',original_text=meaning['original_text'],context='review.social_activity',role=meaning['role'],dress_code=None,formality=meaning.get('formality'),grammar='review-source-unverified-venue-1.0.0',requirements=meaning.get('requirements',[]),inferred_dress_code=False)
            projected['interpretation_sha256']=digest(dict(event=projected,original=meaning))
            event['interpretation']=projected
            refuse(event['source'],'A coffee meeting does not establish its venue. Confirm the intended setting before relying on venue-specific occasion guidance.')
    # Meaningful subordinate wearer actions cannot be hidden in a broadly
    # accepted question while only their location fragment is interpreted.
    for prediction in result.get('semantic_evidence',[]):
        source=prediction['source'];doc=syntax(source['text'])
        event_spans=[e['source'] for e in result['occasions'] if e['source']['field']==source['field']]
        for token in doc:
            if token.pos_!='VERB' or token.dep_ not in ('advcl','acl','pcomp'):continue
            wearer=any(c.dep_=='nsubj' and c.lower_ in ('i','we') for c in token.children)
            if not wearer and token.dep_!='acl':continue
            if token.lemma_ in base.REVIEW|IMPROVE|{'make','get','feel','appear','seem'}:continue
            start=source['start']+token.idx;end=start+len(token)
            if not any(s['start']<=start<end<=s['end'] for s in event_spans):
                refuse(source,'A wearer activity or purpose outside the resolved event span remains unverified. Clarify the activity and participant role; the partial appearance findings remain available.')


def _evidence_restraint(doc):
    """Source confirmation-policy directives, never clothing constraints."""
    tokens=list(doc);root=next(iter(doc.sents)).root;lemmas={t.lemma_ for t in tokens}
    if lemmas-{'leave','keep','use','guess','infer','assume','unknown','uncertain','unconfirmed','confirmed','detail','fact','attribute','only','please','do','not'} and any(t.pos_ not in base.FUNCTION and t.lemma_ not in {'leave','keep','use','guess','infer','assume','unknown','uncertain','unconfirmed','confirmed','detail','fact','attribute','only','please','do','not'} for t in tokens):return None
    if root.lemma_ in ('leave','keep') and lemmas & {'unknown','unconfirmed','uncertain'} and lemmas & {'detail','fact','attribute'}:return 'preserve_unknown'
    if root.lemma_=='use' and 'confirmed' in lemmas and 'only' in lemmas:return 'confirmed_only'
    if root.lemma_ in ('guess','infer','assume') and any(c.dep_=='neg' for c in root.children):return 'preserve_unknown'
    return None


def _logical_condition(raw,doc):
    """Two missing typed frames over existing enums; no new clothing taxonomy."""
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    from app.application.nlp.compositional_request_v1 import NOUNS
    from .review_requirements import EXACT_TARGETS
    tokens=list(doc);words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens}
    if words & {'if','unless','not',"n't",'no','except','without','neither','prefer','rather'} or any(t.text in ('?','"','\u201c','\u201d') for t in tokens):return None
    nouns=[t for t in tokens if t.lower_ in EXACT_TARGETS and t.lower_ in NOUNS]
    fields=descriptor_matches(raw);predicates=[];role='all_selected';quantifier='all_present'
    if 'or' in words and len(nouns)>=2 and len({NOUNS[t.lower_][0] for t in nouns})==1 and 'require' in lemmas:
        if any(field!='category' for _,_,field,_ in fields):return None
        role=NOUNS[nouns[0].lower_][0];quantifier='exists'
        predicates=[dict(attribute='category',operator='in',values=list(dict.fromkeys(t.lower_ for t in nouns)))]
    elif words & {'all','every'} and words & {'must','shall'} and not nouns and not 'or' in words and fields:
        subjects=[t for t in tokens if t.dep_=='nsubj']
        if len(subjects)!=1 or subjects[0].lemma_.lower() not in WHOLE|{'item'}:return None
        if len({field for _,_,field,_ in fields})!=len(fields):return None
        predicates=[dict(attribute=field,operator='contains_any' if field in ('style','pattern') else 'in',values=[value.replace(' ','_')]) for _,_,field,value in fields]
    else:return None
    indices={t.i for a,b,_,_ in fields for t in tokens if a<=t.idx<t.idx+len(t)<=b}|{t.i for t in nouns}
    allowed=WHOLE|{'item','require','be','please'}
    if any(not(t.is_punct or t.i in indices or t.pos_ in base.FUNCTION or t.lemma_.lower() in allowed) for t in tokens):return None
    document=dict(request={},hard_intent=dict(conditions=dict(groups=[dict(role=role,quantifier=quantifier,conditions=predicates)])),optional=None,grammar_version='review-source-logical-frames-1.0.0')
    document['revision']=digest(dict(source=raw,document=document));return document


def _event(raw,doc,reader,proposal):
    from .occasion import OccasionUnavailable
    from app.development.mixed_wardrobe.semantic_model import ModelUnavailable
    try:value=prior._event(raw,doc,reader,proposal)
    except (OccasionUnavailable,ModelUnavailable):raise
    except ValueError:value=None
    from app.development.mixed_wardrobe.semantic_requested_actions import TRANSACTIONS
    tokens=list(doc)
    lemmas={t.lemma_.lower() for t in tokens}
    if value and value.get('activity_class') and value['role']=='unspecified':
        attendees=[t for t in tokens if t.lemma_=='attend' and (strict._first_person(t) or t.tag_=='VBG' and t.dep_=='ROOT')]
        if len(attendees)==1 and value['version']=='outfit-review-occasion-1.1.0':
            from .activity_occasion import identity_hash
            value=deepcopy(value);value['role']='attendee';t=attendees[0]
            value['role_source'].append(dict(start=t.idx,end=t.idx+len(t),text=t.text));value['interpretation_sha256']=identity_hash({k:v for k,v in value.items() if k!='interpretation_sha256'})
    if (value is None or value['context']=='review.social_activity') and lemmas & {'meet','meeting'} and lemmas & {'friend','friends'} and strict._covered(tokens,{'meet','meeting','friend','friends'}):
        event=dict(version='outfit-review-occasion-1.0.0',original_text=raw,context='everyday.casual_outing',role='unspecified',dress_code=None,formality=None,grammar='review-source-registered-companion-event-1.0.0',requirements=[],inferred_dress_code=False)
        event['interpretation_sha256']=digest(dict(event=event,parent=value));return event
    roles={t.lower_ for t in tokens if t.lower_ in ('candidate','interviewer','presenter','attendee')}
    anchors={t.lemma_ for t in tokens if t.pos_=='NOUN'} & {'interview','presentation'}
    if len(roles)==1 and len(anchors)==1 and not(value and (value.get('requirements') or value.get('formality') or value.get('dress_code'))):
        anchor=next(iter(anchors));role=next(iter(roles));compatible=role in (('candidate','interviewer') if anchor=='interview' else ('presenter','attendee'))
        vocabulary={'job','interview','presentation','academic','university','candidate','interviewer','presenter','attendee','be','give','attend','conduct'}
        if compatible and strict._covered(tokens,vocabulary):
            event=dict(version='outfit-review-occasion-1.0.0',original_text=raw,context='professional.job_interview' if anchor=='interview' else 'academic.presentation',role=role,dress_code=None,formality=None,grammar='review-source-explicit-event-role-1.0.0',requirements=[],inferred_dress_code=False)
            event['interpretation_sha256']=digest(dict(event=event,parent=value,role_evidence=[dict(start=t.idx,end=t.idx+len(t),text=t.text) for t in tokens if t.lower_ in roles]));return event
    transactions=[t for t in tokens if t.lemma_ in TRANSACTIONS and t.pos_=='VERB' or t.lower_=='shopping' and t.pos_=='NOUN']
    if transactions:
        for t in transactions:
            chain=[t,*_nodes(t)];subjects=[s for n in chain for s in n.children if s.dep_=='nsubj']
            wearer=subjects and all(s.lower_ in ('i','we') for s in subjects)
            fragment=not subjects and (t.lower_=='shopping' or t.tag_=='VBG')
            if not(wearer or fragment) or any(c.dep_=='neg' for n in chain for c in n.children):raise ValueError('A purchase command or negated activity is not shopping participation')
        if value is None or not(value.get('requirements') or value.get('formality') or value.get('dress_code')):
            event=dict(version='outfit-review-occasion-1.0.0',original_text=raw,context='everyday.shopping',role='unspecified',dress_code=None,formality=None,grammar='review-source-shopping-participation-1.0.0',requirements=[],inferred_dress_code=False)
            event['interpretation_sha256']=digest(dict(event=event,source_actions=[dict(start=t.idx,end=t.idx+len(t),text=t.text) for t in transactions],parent=value));return event
    if value is None:raise ValueError('Activity or role unresolved')
    return value
