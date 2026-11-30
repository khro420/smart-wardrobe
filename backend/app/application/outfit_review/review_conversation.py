"""Source-bound conversational annotations for the existing reviewer assembler.

Speech acts, referential scope and counterfactual proposals are separate from
mandatory compilation. No clothing facts or model predictions are created here.
"""
from copy import deepcopy
from . import review_source as src,review_request_consolidated as assembler,review_conditions
from .review_request_v126 import wearer
VERSION='review-conversation-scope-1.0.0'


def span(raw,tokens,field):
    a,b=src.bounds(tokens);return dict(field=field,start=a,end=b,text=raw[a:b])


def references(raw,tokens,field):
    out=src.selectors(raw,tokens)
    for row in out:
        a,b=row.pop('start'),row.pop('end');row['source']=dict(field=field,start=a,end=b,text=raw[a:b])
        for d in row.get('reference_attributes',[]):
            a,b=d.pop('start'),d.pop('end');d['source']=dict(field=field,start=a,end=b,text=raw[a:b])
    return out


def closed_preservation(tokens,root,selected):
    covered={root.i}
    for row in selected:
        spans=[row['source'],*[a['source'] for a in row.get('reference_attributes',[])]]
        covered.update(t.i for t in tokens if any(s['start']<=t.idx<t.idx+len(t)<=s['end'] for s in spans))
    return all(t.i in covered or t.pos_ in assembler.language.FUNCTION or t.lemma_ in src.WHOLE for t in tokens)


def role_negations(tokens):
    roles={'presenter':'presenter','audience':'attendee','attendee':'attendee','candidate':'candidate','interviewee':'candidate','interviewer':'interviewer'}
    removed=set();excluded=[]
    for n in [t for t in tokens if t.dep_=='neg']:
        if n.head.lemma_ in ('give','present','attend'):
            excluded.append('attendee' if n.head.lemma_=='attend' else 'presenter');removed.update(t.i for t in n.head.subtree);continue
        targets=[t for t in tokens if t.lemma_ in roles and (n.head==t or t.dep_=='appos' and t.head==n.head and n.idx<t.idx)]
        if len(targets)!=1:return None
        excluded.append(roles[targets[0].lemma_]);removed.add(n.i);removed.update(t.i for t in targets[0].subtree)
    return removed,excluded


def plan(raw,tokens,field):
    if field=='requirements':return {}
    root=src.root(tokens);lemmas={t.lemma_.lower() for t in tokens};words={t.lower_ for t in tokens};result={}
    # All genuine obligation, external-action and unsupported-property content
    # continues through the existing strict path, not a conversational bypass.
    strong=bool(lemmas & assembler.OBLIGATIONS or words & {'must','required','forbidden'})
    if strong:
        if root.lemma_ in ('keep','retain','stay','leave') and not any(t.dep_=='neg' for t in tokens) and not any(t.pos_=='ADJ' and t.dep_ not in ('amod','compound') for t in tokens):
            selected=references(raw,tokens,field)
            if selected and (root.lemma_!='leave' or {'as','is'}<=words) and closed_preservation(tokens,root,selected):return dict(speech_act='annotation',kind='preservation',preserve=dict(kind='garments',selectors=selected,source=span(raw,tokens,field)))
        return {}
    if root.lemma_ in ('wear','have','include') and not any(c.dep_ in ('nsubj','nsubjpass') for c in root.children):
        modals=[c for ancestor in src.ancestors(root) for c in ancestor.children if c.dep_=='aux' and c.lower_ in ('must','shall')]
        if modals:return dict(speech_act='requirement',inherited_strength_source=span(raw,[modals[0]],field))
    if lemmas & {'buy','purchase','order','delete','email','send'} or lemmas & set(assembler.UNSUPPORTED):return {}
    refs=references(raw,tokens,field);s=span(raw,tokens,field)
    appearance_domain=bool(lemmas & (src.WHOLE|src.CATEGORIES) or refs)
    in_session=any(t.lemma_ in src.WHOLE|src.CATEGORIES for t in getattr(root,'nodes',tokens)) if hasattr(root,'nodes') else any(t.lemma_ in src.WHOLE|src.CATEGORIES for t in root.doc)
    subjects=[t for t in tokens if t.dep_ in ('nsubj','nsubjpass')]
    question=any(t.text=='?' or t.lower_ in ('how','what','which') for t in tokens) or any(t.pos_=='AUX' and subjects and t.idx<min(x.idx for x in subjects) for t in tokens)
    session_only=not any(t.pos_ in ('NOUN','PROPN') and t.lemma_ not in src.WHOLE|src.CATEGORIES|set(assembler.AXES)|{'tone','opinion','take','review','change','improvement','reason','option'} for t in tokens)
    comparative=[t for t in tokens if t.tag_=='JJR' or t.lower_ in ('smarter','cleaner') or any(c.lower_ in ('more','less','too','overly') for c in t.children)]
    goals=[]
    for t in comparative:
        if t.lemma_ not in ('smart','smarter','professional','clean','cleaner','casual','formal','busy'):continue
        modifiers=[c for c in t.children if c.lower_ in ('more','less','too','overly')]
        direction='less' if any(c.lower_=='less' for c in modifiers) else 'excessive' if any(c.lower_ in ('too','overly') for c in modifiers) else 'more'
        value=t.lemma_;style='smart_casual' if value in ('smart','smarter') else value if value in ('casual','formal') else None
        kind='style' if style else 'professional' if value=='professional' else 'pattern' if value=='busy' else 'relative_description'
        goals.append(dict(style=style,value=style or ('cleaner' if value in ('clean','cleaner') else value),kind=kind,direction=direction,mandatory=False,start=min([t.idx,*[c.idx for c in modifiers]]),end=t.idx+len(t)))
    if 'dress' in lemmas and 'up' in words and 'too' in words:
        t=next(t for t in tokens if t.lemma_=='dress');goals.append(dict(style='formal',value='formal',kind='style',direction='excessive',mandatory=False,start=t.idx,end=max(c.idx+len(c) for c in tokens if c.lower_ in ('up','dressed'))))
    goals=[g for g in goals if appearance_domain or session_only or any(t.lemma_ in ('look','dress') for t in tokens)]
    if goals:
        result.update(targets=goals,speech_act='improvement_request' if not question or lemmas & assembler.IMPROVE else 'review_question',witness=True,session_reference=True,whole_comparison=True)
        if all(t['direction']=='excessive' for t in goals) and not lemmas & assembler.IMPROVE:result['assessment_only']=True
    if root.lemma_=='feel' and appearance_domain and not question:
        return dict(speech_act='annotation',kind='concern',basis='user_expressed_not_a_confirmed_clothing_fact')
    # Appreciation of the wearer's existing piece is not a request to wear it.
    if root.lemma_=='like' and 'my' in words and not words & {'would','rather','prefer'} and refs:
        return dict(speech_act='annotation',kind='appreciation',selectors=refs)
    # Explicit permission is neither an obligation nor a comparison request.
    if 'any' in words and words & {'can','may'} and refs and not any(t.dep_=='neg' for t in tokens):
        axes=[t.lemma_ for t in tokens if t.lemma_ in assembler.AXES]
        allowed=src.CATEGORIES|set(assembler.AXES)|{'have','wear','any','be','allow'}
        if axes and all(t.pos_ in assembler.language.FUNCTION or t.lemma_ in allowed or t.lower_ in allowed for t in tokens):
            return dict(speech_act='annotation',kind='permission',selectors=refs,attributes=axes)
    if refs and lemmas & {'fine','okay','acceptable'} and root.lemma_=='be' and not question:
        return dict(speech_act='annotation',kind='acceptance',selectors=refs)
    # Change-versus-keep is a request for advice, not a requirement or a keep
    # restriction. An ordinary 'should I change X?' also asks for advice.
    decision=question and (appearance_domain or session_only) and (lemmas & assembler.IMPROVE or root.lemma_=='keep' and words & {'as','is'} or 'worth' in lemmas and 'change' in lemmas)
    if decision and not any(t.dep_=='neg' for t in tokens):
        result.update(speech_act='improvement_request',decision=True,witness=True,session_reference=True,whole_comparison=True,axes=['improvement'])
        if refs:result['advice_selectors']=refs
    keeps=[t for t in tokens if t.lemma_ in ('keep','retain') or t.lemma_=='change' and any(p.lower_=='without' for p in src.ancestors(t))]
    if keeps and not result.get('decision'):
        branch=[t for t in keeps[0].subtree if t in tokens];bw={t.lower_ for t in branch};bl={t.lemma_ for t in branch};selected=references(raw,branch,field)
        if selected and not closed_preservation(branch,keeps[0],selected):return result
        attrs=sorted({review_conditions_field(t.lemma_) for t in branch if t.lemma_ in assembler.AXES})
        if attrs and not selected:
            result['preserve']=dict(kind='attributes',attributes=attrs,source=span(raw,branch,field))
        elif selected or bw & {'both','all','any'} and bl & src.WHOLE:
            if not selected:
                selected=[dict(role='all_selected',category=None,explicit_group=True,required_count=2 if 'both' in bw else None,reference_attributes=[],source=span(raw,branch,field),text=raw[branch[0].idx:branch[-1].idx+len(branch[-1])])]
            result['preserve']=dict(kind='garments',selectors=selected,source=span(raw,branch,field))
        if result.get('preserve'):
            result.update(speech_act='improvement_request' if goals or question else 'annotation',kind='preservation' if not goals and not question else 'appearance_goal',whole_comparison=True,witness=True,session_reference=True)
    # Indefinite proposed counterparts are alternatives, never current members.
    proposals=[]
    if words & {'would','could'} and (comparative or 'better' in words):
        for row in refs:
            noun=next((t for t in tokens if t.idx==row['source']['start']),None)
            if noun and any(c.dep_=='det' and c.lower_ in ('a','an') for c in noun.children):proposals.append(row)
    if proposals:
        result.update(kind='alternative',proposals=proposals,focus_selectors=[r for r in refs if r not in proposals],whole_comparison=True,speech_act='review_question',axes=['pattern_relationship'] if any(a['attribute']=='pattern' for r in proposals for a in r['reference_attributes']) else ['general_appearance'],witness=True)
    # Contribution questions require whole-outfit context, with a focused item.
    if refs and 'busy' in lemmas and ('reason' in lemmas or 'make' in lemmas or 'contribute' in lemmas):
        result.update(kind='contribution',focus_selectors=refs,whole_comparison=True,speech_act='review_question',axes=['pattern_relationship','colour_coordination','visual_complexity'],witness=True)
    # Named hue/colour relationships do not ask for a generic style critique.
    if lemmas & {'tone','colour','color','hue','shade'} and lemmas & {'match','help','coordinate','work','suit'} and 'pattern' not in lemmas:
        result.update(axes=['colour_coordination'],speech_act='review_question',witness=True)
        if 'tone' in lemmas:
            result['kind']='colour_link'
            result['colour_focus']=[dict(value=v,source=dict(field=field,start=a,end=b,text=raw[a:b])) for a,b,f,v in review_conditions.descriptors(raw) if f in ('primary_colour','palette_colour') and any(a<=t.idx<t.idx+len(t)<=b and t.head.lemma_ in ('tone','shade','hue') for t in tokens)]
    named=[t for t in tokens if t.lemma_ in assembler.AXES]
    relationships=bool(lemmas & {'match','coordinate','work','clash','compatible'} or 'suitable' in lemmas and 'together' in words)
    allowed_nouns=src.WHOLE|src.CATEGORIES|set(assembler.AXES)|{'coordination','compatibility','clash'}
    if named and relationships and not any(t.dep_=='poss' and t.lower_ not in ('my','our','its') for t in tokens) and not any(t.pos_ in ('NOUN','PROPN') and t.lemma_ not in allowed_nouns for t in tokens):
        result.update(speech_act='review_question',witness=True,axes=sorted({assembler.AXES[t.lemma_] for t in named}))
    # A plain garment adjective is not enough to bypass unknown speech content.
    if appearance_domain and (root.lemma_ in ('complement','think') or session_only and any(t.lemma_=='complement' and t.pos_=='VERB' for t in tokens)) and not any(t.dep_=='neg' for t in tokens):result.update(speech_act='review_question',witness=True)
    if appearance_domain and root.lemma_=='feel':result.setdefault('speech_act','review_question')  # Existing NLI must support the opinion meaning; feel alone proves nothing.
    if in_session and not appearance_domain and root.lemma_=='think' and question and all(t.pos_ not in ('NOUN','PROPN') for t in tokens):result.update(speech_act='review_question',witness=True,session_reference=True)
    context=list(getattr(root,'nodes',[])) if hasattr(root,'nodes') else list(root.sent)
    context_lemmas={t.lemma_ for t in context}
    if lemmas & {'mainly','more'} and context_lemmas & {'pattern','print'} and context_lemmas & {'colour','color'} and (lemmas & {'pattern','print','colour','color'}):
        result.update(relative_contribution=True,speech_act='review_question',axes=['pattern_relationship','colour_coordination'],witness=True,whole_comparison=True)
        result['related_axis_sources']=[span(raw,[t],field) for t in context if t.lemma_ in assembler.AXES]

    contrast=role_negations(tokens)
    if lemmas & {'presentation','present','interview'} and contrast and contrast[1]:result.update(speech_act='review_question' if question else 'statement',witness=True)
    return result


def review_conditions_field(lemma):return {'colour':'colours','color':'colours','style':'style','pattern':'pattern','layer':'layers','layering':'layers','hue':'colours','shade':'colours'}.get(lemma,lemma)


def events(raw,tokens,reader,wearer_reader=None):
    wearer_of=wearer_reader or wearer
    contrast=role_negations(tokens)
    if contrast is None:raise ValueError('Clarify the negated activity; it has not become a clothing requirement.')
    excluded,role_exclusions=contrast;positive=[t for t in tokens if t.i not in excluded]
    lemmas={t.lemma_ for t in positive}
    if 'interview' in lemmas and not lemmas & {'job','employment','employer','applicant'}:
        passive=any(t.lemma_=='interview' and any(c.dep_ in ('auxpass','nsubjpass') for c in t.children) and wearer_of(t) for t in positive)
        active=any(t.lemma_ in ('interview','conduct') and t.pos_=='VERB' and wearer_of(t) and not any(c.dep_ in ('auxpass','nsubjpass') for c in t.children) for t in positive)
        role='interviewer' if 'interviewer' in lemmas or active else 'candidate' if lemmas & {'candidate','interviewee'} or passive else 'unspecified'
        if role=='unspecified':raise ValueError('Will you conduct the interview or be interviewed? Its type is not established.')
        value=dict(version='outfit-review-occasion-1.0.0',context='review.interview',role=role,activity_class='interview',dress_code=None,formality=None,requirements=[],inferred_dress_code=False,grammar=VERSION)
    elif 'date' in lemmas:
        value=dict(version='outfit-review-occasion-1.0.0',context='social.date',role='unspecified',dress_code=None,formality=None,requirements=[],inferred_dress_code=False,grammar=VERSION)
    else:
        try:value=assembler._events(raw,positive,reader,wearer_reader=wearer_of)
        except ValueError:
            if lemmas & {'presentation','present'} and not any(wearer_of(t) is False and t.pos_=='VERB' for t in positive):
                value=dict(version='outfit-review-occasion-1.0.0',context='academic.presentation',role='unspecified',role_resolution='unresolved',dress_code=None,formality=None,requirements=[],inferred_dress_code=False,grammar=VERSION)
            else:raise
    if value['role'] in role_exclusions:raise ValueError('Your stated participant role is also excluded. Which role should this review assess?')
    value=deepcopy(value);a,b=src.bounds(tokens);value['original_text']=raw[a:b]
    if role_exclusions:value['excluded_roles']=role_exclusions
    value['interpretation_sha256']=assembler.digest({k:v for k,v in value.items() if k!='interpretation_sha256'})
    return value


CONDITION_VERSION='review-confirmed-conditions-1.1.1'
def compile_conditions(raw,tokens,*,optional=False):
    return review_conditions.compile(raw,tokens,optional=optional,named_attributes=True,strict_existentials=True,grammar_version=CONDITION_VERSION)
