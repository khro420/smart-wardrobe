"""Compositional reviewer acquisition over the existing MiniLM/spaCy reader.

Only free appearance questions use tolerant, source-covered query frames.
Clothing algebra is compiled from its original source by the existing compiler.
An unsupported independent clause remains visible beside supported findings.
No English regeneration, garment evidence, fuzzy clothing matching or new model.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from . import review_request_candidate as parent
from . import review_request as base

VERSION='outfit-review-request-1.2.0'
digest=base.digest
REFERENTS=parent.WHOLE|{'piece','pieces','garment','garments','clothe','clothes','clothing','top','bottom','bottoms','shirt','shorts','trousers','dress','jacket','combination','this','these','it','anything'}
AXES={'colour':'colour_coordination','color':'colour_coordination','style':'style_relationship','pattern':'pattern_relationship','print':'pattern_relationship'}
OPERATIONS=base.REVIEW|{'check','appear','go','reconsider','tell','get'}
EVALUATION={'good','okay','ok','alright','well','together','compatible','consistent','coordinated','coordinate','coordination','cohesive','conflicting','conflict','contrasting','contrast','better','wrong','out','place','busy','too','much','just','only','known','confirmed','missing','detail','improvement','appearance','way','part','pairing','whole','nice','strong','compete','mix','saved','useful','compare','have','guess'}
CONTROL={'make','help','want','dress','wear','change','improve','suggest','would','rather','ideally','prefer','like','optional','require','possible','seem'}
STRICT={'need','require','must','avoid','without','except','neither','every','all'}


def validate(value,sources):
    if value['version']!=VERSION or value['identity_sha256']!=digest({k:v for k,v in value.items() if k!='identity_sha256'}):raise ValueError('Reviewer request version or identity changed')
    shadow=deepcopy(value);shadow['version']=parent.VERSION;shadow['identity_sha256']=digest({k:v for k,v in shadow.items() if k!='identity_sha256'})
    parent.validate(shadow,sources)
    for row in value.get('segments',[]):
        s=row['source'];raw=sources[s['field']]
        if type(s['start']) is not int or type(s['end']) is not int or not 0<=s['start']<s['end']<=len(raw) or raw[s['start']:s['end']]!=s['text']:raise ValueError('Segment source changed')
    return value


def _units(raw,doc):
    """Split finite requests, never noun/attribute OR or implicit soft binding."""
    result=[]
    for sentence in doc.sents:
        tokens=list(sentence);a=min(t.idx for t in tokens);b=max(t.idx+len(t) for t in tokens)
        if any(t.text in ('"','\u201c','\u201d') or t.lower_ in ('if','unless','whether') for t in tokens):result.append((a,b));continue
        cuts=[]
        for t in tokens:
            if t.dep_!='conj' or t.pos_ not in ('VERB','AUX') or not any(c.dep_ in ('nsubj','csubj') for c in t.children):continue
            branch=list(t.subtree);start=min(x.idx for x in branch)
            if start<=a:continue
            # A strength qualifier modifies its preceding request; it is not a
            # new request with an inherited mandatory interpretation.
            if t.lemma_=='require' and any(c.dep_=='neg' for c in t.children):continue
            cuts.append(start)
        start=a
        for cut in sorted(set(cuts)):
            end=cut
            import re
            link=re.search(r'\s*[,;]?\s*\b(?:and|but)\s*$',raw[start:cut],re.I)
            if link:end=start+link.start()
            if end>start:result.append((start,end))
            start=cut
        if b>start:result.append((start,b))
    return result


def _appearance(raw,doc,excluded=()):
    tokens=[t for t in doc if t.i not in excluded];words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens}
    # Noncritical relation-axis morphology tolerates plural tagging variation;
    # this is never used to map mandatory clothing values.
    axes={AXES.get(t.lemma_.lower(),AXES.get(t.lower_.removesuffix('s'))) for t in tokens};axes.discard(None)
    roots=[s.root for s in doc.sents]
    if len(roots)!=1:return None
    root=roots[0]
    if any(t.text in ('"','\u201c','\u201d') for t in tokens):return None
    if words & {'either','neither','or','no','except'}:return None
    strength_qualifier=any(t.dep_=='neg' and t.head.lemma_=='require' for t in tokens)
    soft=bool(words & {'prefer','ideally','rather','optional'} or root.lemma_=='like' or strength_qualifier)
    availability='if' in words and 'possible' in words and soft
    def ancestors(t):
        chain=[]
        while t.head!=t and t.head not in chain:chain.append(t.head);t=t.head
        return chain
    embedded_question=any(t.lower_=='whether' and any(p.lemma_ in ('check','tell') for p in ancestors(t)) for t in tokens)
    if any(t.lower_ in ('unless','maybe','might') for t in tokens) or 'whether' in words and not embedded_question or 'if' in words and not availability:return None
    restrained=any(t.lower_=='without' and t.head.lemma_ in OPERATIONS|{'review'} for t in tokens) and any(t.lemma_=='guess' for t in tokens)
    if lemmas & STRICT-({'without'} if restrained else set()) and not strength_qualifier:return None
    obligation=words & {'must','shall'} or root.lemma_=='have' and any(t.lemma_=='be' and t.dep_=='xcomp' for t in tokens)
    if obligation:return None
    if any(t.dep_=='neg' for t in tokens) and not strength_qualifier:return None
    descriptors=base.style_descriptors(raw)
    relative=[t for t in tokens if t.lower_ in ('more','less')]
    # The parser supplies comparative morphology; reuse the canonical lemma.
    comparative=[t for t in tokens if t.tag_=='JJR' and len(base.style_descriptors(t.lemma_))==1]
    target=None
    if not relative and len(comparative)==1:
        token=comparative[0];target=dict(style=base.style_descriptors(token.lemma_)[0][2],direction='more',kind='style',mandatory=False,start=token.idx,end=token.idx+len(token))
    if len(relative)==1:
        styles=[(a,b,v) for a,b,v in descriptors if any(a<=t.idx<t.idx+len(t)<=b for t in tokens)]
        if len(styles)==1:target=dict(style=styles[0][2],direction=relative[0].lower_,kind='style',mandatory=False,start=styles[0][0],end=styles[0][1])
        elif words & {'coordinated','cohesive','busy'}:
            token=next(t for t in tokens if t.lower_ in ('coordinated','cohesive','busy'))
            target=dict(style=None,value=token.lower_,direction=relative[0].lower_,kind='pattern' if token.lower_=='busy' else 'coordination',mandatory=False,start=token.idx,end=token.idx+len(token))
        elif 'professional' in words:
            token=next(t for t in tokens if t.lower_=='professional');target=dict(style=None,value='professional',direction=relative[0].lower_,kind='professional',mandatory=False,start=token.idx,end=token.idx+len(token))
    referent=bool(words & REFERENTS or lemmas & REFERENTS or axes or words & {'review','appearance'})
    implicit=root.lemma_ in ('improve','change','reconsider') or target and root.lemma_ in ('want','dress','look','make')
    if not referent and not implicit and not soft:return None
    predicate=root.lemma_ in OPERATIONS|CONTROL|EVALUATION|{'be','do'} or root.lower_ in EVALUATION
    if not predicate:return None
    descriptor_indices={t.i for a,b,_ in descriptors for t in tokens if a<=t.idx<t.idx+len(t)<=b}|{t.i for t in comparative}
    allowed=REFERENTS|set(AXES)|OPERATIONS|EVALUATION|CONTROL|base.SCAFFOLD|{'how','what','which','more','less','professional','please','u','can','could','do','be','i','we','my','our','for','styling','plain','patterned','other'}|({'guess','miss'} if restrained else set())
    missing=[t for t in tokens if not(t.is_space or t.is_punct or t.pos_ in base.FUNCTION or t.i in descriptor_indices or t.lower_ in allowed or t.lemma_.lower() in allowed or t.lower_.removesuffix('s') in AXES)]
    if missing:return None
    # A supported style word inside a question is not a requirement. Requests
    # about an unspecified reference/degree still require clarification.
    if not target and ('better' in words and not lemmas & {'change','make','improve'} or 'too' in words and bool(descriptors)):return None
    if soft and not target:
        if len(descriptors)!=1:return None
        _,_,style=descriptors[0]
        if any(t.pos_=='NOUN' and t.lower_ not in REFERENTS|EVALUATION|{'styling','style'} and t.i not in descriptor_indices for t in tokens):return None
        predicate=dict(attribute='style',operator='contains_any',values=[style])
        optional=dict(role='all_selected',quantifier='exists' if 'something' in words else 'all_present',predicates=[predicate])
        document=dict(request={},hard_intent=None,optional=optional,grammar_version='review-source-preference-1.0.0')
        document['revision']=digest(dict(source=raw,document=document))
        return dict(kinds=['desired_appearance'],document=document,target=None)
    kinds=sorted(axes)
    if words & {'plain','patterned'} and not kinds:kinds.append('pattern_relationship')
    if any(t.lower_=='over' and t.dep_=='prep' for t in tokens):kinds.append('layering_relationship')
    if target:
        kinds+=['style_transformation' if target['kind'] in ('style','professional') else 'coordination_improvement','improvement']
    elif lemmas & {'improve','change','suggest','reconsider','improvement'} or 'wrong' in words or 'better' in words:kinds.append('improvement')
    if not kinds:kinds=['general_appearance']
    # Too formal/busy needs a target rather than a universal degree judgment.
    if 'too' in words and not kinds:return None
    return dict(kinds=sorted(set(kinds)),document=None,target=target)


def _event(raw,doc,occasion_reader,proposal_reader):
    """Existing model activity meaning plus bounded registered role projection.

    Nominal events are not actions performed by the assistant. Only exact
    registered presentation/interview anchors and explicit participant syntax
    can repair the legacy nominal-event reader's role refusal.
    """
    try:value=occasion_reader(raw)
    except ValueError:value=None
    # Refining an event label must never discard embedded clothing conditions
    # or an explicitly supplied formality/dress-code interpretation.
    if value and (value.get('requirements') or value.get('formality') or value.get('dress_code')):return value
    tokens=list(doc)
    if any(t.dep_=='neg' or t.lower_ in ('if','unless','or','either') for t in tokens):return value
    anchors=[t for t in tokens if t.lemma_ in ('presentation','interview') and t.pos_=='NOUN']
    if not anchors and value and value.get('activity_class')=='academic_activity':
        # The activity model already established the academic domain. An
        # active first-person present predicate supplies the participant role;
        # it must not be discarded merely because no event noun is present.
        roots=[s.root for s in doc.sents]
        if len(roots)==1 and roots[0].lemma_=='present' and roots[0].pos_=='VERB' and parent._first_person(roots[0]):
            event=dict(version='outfit-review-occasion-1.0.0',original_text=raw,context='academic.presentation',role='presenter',dress_code=None,formality=None,grammar='review-source-active-event-role-1.0.0',requirements=[],inferred_dress_code=False)
            event['interpretation_sha256']=digest(dict(event=event,parent=value,role_source=dict(start=roots[0].idx,end=roots[0].idx+len(roots[0]),text=roots[0].text)))
            return event
    if len(anchors)!=1:return value
    anchor=anchors[0];context='academic.presentation' if anchor.lemma_=='presentation' else 'professional.job_interview'
    if value and value['context']==context and value['role']!='unspecified':return value
    choices={'give':'presenter','present':'presenter','attend':'attendee'} if anchor.lemma_=='presentation' else {'conduct':'interviewer'}
    roles={t.lower_ for t in tokens if t.lower_ in set(choices.values())|({'candidate','interviewer'} if anchor.lemma_=='interview' else set())}
    for t in tokens:
        if t.lemma_ not in choices:continue
        subjects=[c for c in t.children if c.dep_=='nsubj']
        wearer=subjects and all(c.lower_ in ('i','we') for c in subjects) or not subjects and t.tag_=='VBG' and t.dep_=='ROOT'
        if wearer and (anchor in t.subtree or t.dep_=='relcl' and t.head==anchor):roles.add(choices[t.lemma_])
    if len(roles)!=1:return value
    allowed=set(choices)|set(choices.values())|{'presentation','interview','job','academic','university','candidate','interviewer','be','please'}
    if not parent._covered(tokens,allowed):return value
    proposal=proposal_reader(raw)
    if proposal['slots'].get('unsupported'):return value
    event=dict(version='outfit-review-occasion-1.0.0',original_text=raw,context=context,role=next(iter(roles)),dress_code=None,formality=None,
               grammar='review-source-registered-role-1.0.0',requirements=[],inferred_dress_code=False)
    event['interpretation_sha256']=digest(dict(event=event,parent=value,proposal=proposal,source_roles=[dict(start=t.idx,end=t.idx+len(t),text=t.text) for t in tokens if t.lemma_ in choices or t.lower_ in roles]))
    return event


def _attribute_condition(raw,doc):
    """Small source-covered copular/obligation bridge using existing enums.

    The shared compiler remains first. This bridge has no generated English,
    fuzzy noun mappings, new attributes or event/wardrobe evidence. One member
    and its conjunctive descriptors are required; cross-member OR is refused.
    """
    from app.development.mixed_wardrobe.semantic_typed_source import descriptor_matches
    from app.application.nlp.compositional_request_v1 import NOUNS
    from .review_requirements import EXACT_TARGETS
    tokens=list(doc);words={t.lower_ for t in tokens};root=next(iter(doc.sents)).root
    if any(t.text in ('"','\u201c','\u201d') or t.lower_ in ('unless','whether','maybe','might') for t in tokens):return None
    revoked=any(t.dep_=='neg' and t.head.lemma_=='require' for t in tokens)
    soft=bool(words & {'prefer','ideally','rather','optional'} or root.lemma_=='like' or revoked)
    if 'if' in words and not (soft and 'possible' in words):return None
    negatives=[t for t in tokens if t.dep_=='neg' or t.lower_ in ('no','without','never')]
    if len(negatives)>1 or negatives and not revoked and not (root.lower_=='no' or root.pos_=='NOUN' and any(t.lower_=='no' for t in negatives) or root.lemma_ in ('wear','avoid')):return None
    if '?' in words or words & {'except','either','neither'}:return None
    actor=any(t.dep_=='nsubj' and t.lower_ in ('i','we') for t in root.children)
    code=any(t.lemma_=='code' and t.dep_=='nsubj' and any(c.lemma_=='dress' for c in t.children) for t in root.children)
    copular=root.lemma_ in ('be','have') and any(t.dep_=='nsubj' and (t.lower_ in REFERENTS|{'garment','item'} or t.lemma_ in REFERENTS|{'garment','item'}) for t in root.children) and bool(words & {'must','should','shall','to'})
    command=(root.lemma_ in ('need','require','prefer','like') and actor or root.lemma_=='require' and code or root.lemma_=='wear' and actor and bool(words & {'must','cannot','not'}) or copular or root.pos_=='NOUN' and 'no' in words)
    # A revoked obligation retains only its explicit optional appearance aim.
    if revoked and actor and root.lemma_=='want':command=True
    if not command:return None
    nouns=[t for t in tokens if t.lower_ in NOUNS and t.pos_ in ('NOUN','PROPN')]
    if len(nouns)>1:return None
    descriptors=descriptor_matches(raw)
    if 'or' in words and len(descriptors)<2:return None
    if not descriptors and not nouns:return None
    selected={t.i for a,b,_,_ in descriptors for t in tokens if a<=t.idx<t.idx+len(t)<=b}|{t.i for t in nouns}
    allowed={'need','require','prefer','like','want','wear','look','be','have','dress','code','outfit','clothes','clothing','garment','item','sleeve','please','if','possible','ideally','optional','rather','not','no','required','every','all','at','least','one'}
    if any(not(t.is_punct or t.is_space or t.i in selected or t.pos_ in base.FUNCTION or t.lemma_.lower() in allowed or t.lower_ in allowed) for t in tokens):return None
    role=NOUNS[nouns[0].lower_][0] if nouns else ('upper' if any(t.lemma_=='sleeve' for t in tokens) or any(field=='sleeve_length' for _,_,field,_ in descriptors) else 'all_selected')
    whole=not nouns and role=='all_selected'
    quantifier='none' if negatives and not revoked else 'all_present' if whole and not ('least' in words and 'one' in words) else 'exists'
    predicates=[]
    if nouns and nouns[0].lower_ in EXACT_TARGETS:predicates.append(dict(attribute='category',operator='in',values=[nouns[0].lower_]))
    by_field={}
    for a,b,field,value in descriptors:by_field.setdefault(field,[]).append((a,b,value.replace(' ','_')))
    for field,entries in by_field.items():
        values=list(dict.fromkeys(v for a,b,v in entries))
        if len(values)>1:
            # A disjunction is licensed only between values of this one field.
            for (_,b,_),(a,_,_) in zip(entries,entries[1:]):
                if not any(t.lower_=='or' and b<=t.idx<a for t in tokens):return None
        predicates.append(dict(attribute=field,operator='contains_any' if field in ('style','pattern') else 'in',values=values))
    if not predicates:return None
    document=dict(request={},hard_intent=None,optional=None,grammar_version='review-source-attribute-conditions-1.0.0')
    group=dict(role=role,quantifier=quantifier)
    if soft:document['optional']=dict(**group,predicates=predicates)
    else:document['hard_intent']=dict(conditions=dict(groups=[dict(**group,conditions=predicates)]))
    document['revision']=digest(dict(source=raw,document=document));return document


def interpret(goal,occasion,requirements,*,parser=None,compiler=None,occasion_reader=None,proposal_reader=None):
    provided=parser is not None;parser=parser or base.parse;compiler=compiler or base.compile_clause;occasion_reader=occasion_reader or base.activity
    from app.application.nlp.compositional_input_v1 import normalize
    from app.application.nlp.natural_input_v1 import original_span
    cache={}
    def syntax(text):
        if text not in cache:cache[text]=parser(text)
        return cache[text]
    sources=dict(goal=goal,occasion=occasion,requirements=requirements)
    result=dict(version=VERSION,sources=sources,intents=[],clauses=[],occasions=[],unresolved=[],appearance_targets=[],segments=[],fully_interpreted=False,
        syntax_identity=dict(retained_parser_control=True) if provided else __import__('app.development.mixed_wardrobe.semantic_model',fromlist=['identity']).identity(),
        adapter_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),parent_adapter_sha256=sha256(Path(parent.__file__).read_bytes()).hexdigest())
    def source(field,a,b):return dict(field=field,start=a,end=b,text=sources[field][a:b])
    for field,raw in sources.items():
        if not raw.strip():continue
        if field=='occasion':
            try:result['occasions'].append(dict(source=source(field,0,len(raw)),interpretation=occasion_reader(raw)))
            except ValueError:result['unresolved'].append(dict(source=source(field,0,len(raw)),reason='Clarify the activity and your role; no dress code has been inferred'))
            continue
        try:units=_units(raw,syntax(raw))
        except ValueError:
            result['unresolved'].append(dict(source=source(field,0,len(raw)),reason='Local language interpretation unavailable'));continue
        for a,b in units:
            text=raw[a:b];entry=source(field,a,b);result['segments'].append(dict(source=entry,meaning='independent_source_clause'))
            args=dict(goal=text if field=='goal' else '',occasion='',requirements=text if field=='requirements' else '')
            old=parent.interpret(**args,parser=syntax,compiler=compiler,occasion_reader=occasion_reader,proposal_reader=proposal_reader)
            add={key:deepcopy(old.get(key,[])) for key in ('intents','clauses','occasions','unresolved','appearance_targets')}
            if add['unresolved']:
                document=_attribute_condition(text,syntax(text))
                if document:
                    predicates=[p for g in (document.get('hard_intent') or {}).get('conditions',{}).get('groups',[]) for p in g['conditions']]
                    kind='desired_appearance' if document.get('optional') or predicates and all(p['attribute']=='style' for p in predicates) else 'clothing_requirement'
                    local=dict(field=field,start=0,end=len(text),text=text)
                    add=dict(intents=[dict(kind=kind,covered=True,source=local)],clauses=[dict(source=local,document=document,optional=document.get('optional') is not None)],occasions=[],unresolved=[],appearance_targets=[])
            if field=='goal':
                try:
                    mapping=normalize(text);flex=_appearance(mapping['normalized_text'],syntax(mapping['normalized_text']))
                except ValueError:flex=None
                if flex and (add['unresolved'] or not add['clauses'] and not add['occasions'] or flex['target'] and all(c['document'].get('hard_intent') is None for c in add['clauses'])):
                    add=dict(intents=[dict(kind=k,covered=True,source=dict(field=field,start=0,end=len(text),text=text)) for k in flex['kinds']],clauses=[],occasions=[],unresolved=[],appearance_targets=[])
                    if flex['document']:add['clauses'].append(dict(source=dict(field=field,start=0,end=len(text),text=text),document=flex['document'],optional=True))
                    if flex['target']:
                        target=deepcopy(flex['target']);span=original_span(mapping,target.pop('start'),target.pop('end'));target['source']=dict(field=field,**{k:span[k] for k in ('start','end','text')});add['appearance_targets'].append(target)
                elif add['unresolved'] or add['clauses'] and not any((c['document'].get('hard_intent') or {}).get('conditions',{}).get('groups') or c['document'].get('optional') for c in add['clauses']):
                    doc=syntax(text);root=next(iter(doc.sents)).root
                    # Cover an independently interpreted purpose branch while
                    # retaining the exact review wrapper and all its modifiers.
                    candidates=[]
                    for token in doc:
                        if token.dep_!='prep' or token.lower_ not in ('for','at','to'):continue
                        if token.head.lemma_ not in OPERATIONS|{'appropriate','suitable','review','appearance'}:continue
                        children=[c for c in token.children if c.dep_ in ('pobj','pcomp')]
                        if len(children)!=1:continue
                        branch=list(children[0].subtree);start=min(t.idx for t in branch);end=max(t.idx+len(t) for t in branch)
                        try:event=_event(text[start:end],syntax(text[start:end]),occasion_reader,proposal_reader or parent.context_proposal)
                        except ValueError:continue
                        if event is None:continue
                        wrapper=_appearance(text,doc,{token.i}|{t.i for t in branch})
                        if wrapper:candidates.append((start,end,event))
                    if len(candidates)==1:
                        start,end,event=candidates[0]
                        add=dict(intents=[dict(kind='occasion_appearance',covered=True,source=dict(field=field,start=0,end=len(text),text=text))],clauses=[],occasions=[dict(source=dict(field=field,start=start,end=end,text=text[start:end]),interpretation=event)],unresolved=[],appearance_targets=[])
                    actor=any(t.dep_=='nsubj' and t.lower_ in ('i','we') for t in root.children)
                    if actor and root.pos_=='VERB' and root.lemma_ not in STRICT|CONTROL|OPERATIONS and not any(t.lower_ in ('if','unless') for t in doc):
                        try:
                            event=_event(text,doc,occasion_reader,proposal_reader or parent.context_proposal)
                            if event is None:raise ValueError('Activity unresolved')
                            if event['context']!='review.general_activity':
                                add=dict(intents=[dict(kind='occasion_appearance',covered=True,source=dict(field=field,start=0,end=len(text),text=text))],clauses=[],occasions=[dict(source=dict(field=field,start=0,end=len(text),text=text),interpretation=event)],unresolved=[],appearance_targets=[])
                        except ValueError:pass
            # A legacy accepted broad event can still lose an explicit role.
            # Refine only from its original source and captured activity proof.
            for event_row in add['occasions']:
                event_text=event_row['source']['text']
                event=_event(event_text,syntax(event_text),occasion_reader,proposal_reader or parent.context_proposal)
                if event is not None:event_row['interpretation']=event
                if event_row['interpretation']['context']=='review.general_activity':
                    add['unresolved'].append(dict(source=deepcopy(event_row['source']),reason='The activity is recorded but its specific meaning remains unverified; clarify the occasion before relying on its suitability assessment'))
            for key,rows in add.items():
                for row in rows:
                    # Several historical rows intentionally share one source
                    # object. Never offset that shared object more than once.
                    s=row['source'];row['source']=source(field,s['start']+a,s['end']+a)
                result[key].extend(rows)
    # Requirements remain globally conjunctive. Event conflict checks do not
    # equate two different sports just because they share a broad class.
    meanings={(e['interpretation']['context'],e['interpretation']['role'],(e['interpretation'].get('activity') or {}).get('text','').lower()) for e in result['occasions']}
    if len(meanings)>1:result['unresolved'].append(dict(source=source('goal',0,len(goal)),reason='The request contains different activity or role meanings; clarify the intended occasion'))
    # A general question following an explicit activity is about that activity.
    if result['occasions']:
        for intent in result['intents']:
            if intent['kind']=='general_appearance':intent['kind']='occasion_appearance'
    # Only exact same-scope, same-predicate mandatory opposites are contradictory.
    groups=[(c,g) for c in result['clauses'] for g in (c['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]
    for n,(clause,group) in enumerate(groups):
        for other,previous in groups[:n]:
            def predicates(g):return sorted((p['attribute'],p['operator'],tuple(sorted(p['values']))) for p in g['conditions'])
            if group['role']==previous['role'] and predicates(group)==predicates(previous) and {group['quantifier'],previous['quantifier']}=={'exists','none'}:
                result['unresolved'].append(dict(source=deepcopy(clause['source']),reason='The same mandatory garment condition is both required and prohibited; clarify which applies'))
    for clause in result['clauses']:
        preference=clause['document'].get('optional')
        if not preference:continue
        for _,group in groups:
            if group['role']!=preference['role'] or group['quantifier']!='exists':continue
            if any(p['attribute'] in ('sleeve_length','primary_colour') and p['attribute']==q['attribute'] and not set(p['values']) & set(q['values']) for p in group['conditions'] for q in preference.get('predicates',[])):
                result['unresolved'].append(dict(source=deepcopy(clause['source']),reason='The optional attribute differs from a mandatory condition in the same garment scope; clarify whether to keep the requirement'))
    result['fully_interpreted']=not result['unresolved'];result['identity_sha256']=digest(result)
    return validate(result,sources)
