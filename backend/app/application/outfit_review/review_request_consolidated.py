"""Inactive single-pass request assembler. No historical interpret() cascade.

One original source parse supplies speech act, event graph, member references,
targets and condition units. Shared compiler evidence and NLI evidence occupy
different roles; missing retained evidence is explicitly unevaluated.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from . import review_request as language,review_source as src,review_requirement_source as conditions,review_intent_semantics as semantics

VERSION='outfit-review-request-1.2.0'
ASSEMBLY='source-bound-review-assembler-1.0.0'
digest=language.digest
AXES={'colour':'colour_coordination','color':'colour_coordination','hue':'colour_coordination','shade':'colour_coordination','style':'style_relationship','pattern':'pattern_relationship','print':'pattern_relationship','layer':'layering_relationship','layering':'layering_relationship'}
IMPROVE={'improve','improvement','change','adjust','reconsider','suggest','suggestion','advice','refine'}
OPINION={'opinion','take','review','check','assessment','appearance','look'}
OBLIGATIONS={'need','require','must','shall','avoid','forbid','prohibit'}
UNSUPPORTED={'comfort':'Comfort is not established by confirmed appearance attributes.','comfortable':'Comfort is not established by confirmed appearance attributes.','measurement':'Body measurements cannot be established from these garment attributes.','grip':'Grip and sports performance are not verified by appearance.','performance':'Sports performance is outside this appearance review.','injury':'Injury protection is not verified by appearance.','weather':'Weather suitability requires evidence this appearance review does not have.','warm':'Warmth cannot be guaranteed from appearance attributes.','waterproof':'Waterproof performance cannot be verified from appearance.','body':'Body shape and attractiveness are outside this garment-appearance review.'}


def validate(value,sources,*,expected_version=VERSION):
    if value['version']!=expected_version or value['sources']!=sources or value['identity_sha256']!=digest({k:v for k,v in value.items() if k!='identity_sha256'}):raise ValueError('Consolidated request identity changed')
    def visit(node):
        if isinstance(node,dict):
            if {'field','start','end','text'}<=set(node):
                raw=sources.get(node['field']);a=node['start'];b=node['end']
                if raw is None or type(a) is not int or type(b) is not int or not 0<=a<b<=len(raw) or raw[a:b]!=node['text']:raise ValueError('Consolidated source span changed')
            for v in node.values():visit(v)
        elif isinstance(node,list):
            for v in node:visit(v)
    for key in ('intents','clauses','occasions','appearance_targets','comparison_scopes','restrictions','unresolved','components'):visit(value[key])
    for row in value['clauses']:
        if row['document']['grammar_version']==conditions.VERSION:
            conditions.validate(row['document'])
            document=row['document'];expected=digest(dict(source=row['source']['text'],document={k:v for k,v in document.items() if k!='revision'}))
            if document['revision']!=expected:raise ValueError('Exact condition source or document changed')
    if value['fully_interpreted']!=(not value['unresolved']):raise ValueError('Coverage and unresolved meanings differ')
    return value


def _speech(tokens,field):
    words={t.lower_ for t in tokens};lemmas={t.lemma_.lower() for t in tokens};root=src.root(tokens)
    opinion=bool(lemmas & OPINION and (words & {'how','whether','what'} or lemmas & {'opinion','take','check','review'}))
    epistemic=not lemmas & OBLIGATIONS and any(t.dep_=='neg' and (t.head.lemma_ in ('sure','know') or any(c.lemma_=='sure' for c in t.head.children)) for t in tokens)
    if words & {'if','unless','except'} and not src.optional_condition(tokens) and not src.speech_hypothetical(tokens,IMPROVE):return 'hypothetical'
    if epistemic:return 'uncertain_statement'
    subjects=[t for t in tokens if t.dep_ in ('nsubj','nsubjpass')]
    interrogative=any(t.text=='?' for t in tokens) or any(t.pos_=='AUX' and subjects and t.idx<min(s.idx for s in subjects) for t in tokens)
    if interrogative and (lemmas & OBLIGATIONS or words & {'no','none','forbidden','required'}):return 'requirement_question'
    if lemmas & {'prefer'} or words & {'optional','ideally','rather'} or 'require' in lemmas and 'not' in lemmas and lemmas & {'want','like'}:return 'preference'
    if field=='requirements':return 'requirement'
    restraint=any(t.lower_=='without' and any(c.lemma_ in ('guess','assume','invent') for c in t.children) for t in tokens)
    if restraint and root.lemma_ in language.REVIEW and not lemmas & OBLIGATIONS:return 'review_question'
    if lemmas & OBLIGATIONS or words & {'no','none','without','cannot'} or any(t.dep_=='neg' for t in tokens):return 'requirement'
    if root.lemma_ in ('like','want') and not opinion:
        if not words & {'more','less'} and not any(t.tag_=='JJR' for t in tokens):return 'preference' if root.lemma_=='like' else 'requirement'
    if 'should' in words and not lemmas & IMPROVE and 'what' not in words:return 'requirement'
    if lemmas & IMPROVE:return 'improvement_request'
    if words & {'how','what','which','whether'} or any(t.text=='?' for t in tokens):return 'review_question'
    if src.wearer(root) and root.lemma_ not in language.REVIEW|{'make','feel','like','want','think'}:return 'statement'
    return 'review_question'


def _events(raw,tokens,reader,wearer_reader=None):
    """Keep a maximal event and role together, never select its venue alone."""
    wearer_of=wearer_reader or src.wearer
    lemmas={t.lemma_.lower() for t in tokens};words={t.lower_ for t in tokens};a,b=src.bounds(tokens)
    roles={t.lower_ for t in tokens if t.lower_ in ('presenter','attendee','candidate','interviewer','guest')}
    event=None;role='unspecified'
    wearer=any(wearer_of(t) is True for t in tokens if t.pos_ in ('VERB','AUX'))
    def actor(t):
        stated=wearer_of(t)
        return stated is True or stated is False and any(c.lemma_ in src.WHOLE or c.lower_ in ('this','these','it') for p in [t,*src.ancestors(t)] for c in p.children if c.dep_=='nsubj') and not any(c.dep_=='nsubj' and c.lower_ not in ('this','these','it','i','we') and c.lemma_ not in src.WHOLE for c in t.children)
    if lemmas & {'presentation','present'}:
        event='academic.presentation'
        if 'audience' in lemmas:roles.add('attendee')
        for t in tokens:
            if actor(t) and t.lemma_ in ('give','present','attend'):roles.add('attendee' if t.lemma_=='attend' else 'presenter')
    elif 'interview' in lemmas:
        event='professional.job_interview'
        if 'applicant' in lemmas and any(t.lemma_=='interview' and t.pos_=='VERB' and wearer_of(t) for t in tokens):roles.add('interviewer')
        elif 'applicant' in lemmas:roles.add('candidate')
        if any(t.lemma_=='conduct' and actor(t) and (t.head.lemma_=='interview' or any(c.lemma_=='interview' for c in t.children)) for t in tokens):roles.add('interviewer')
    elif lemmas & {'shop','shopping','buy','purchase','order'}:
        transaction=[t for t in tokens if t.lemma_ in ('buy','purchase','order','shop') or t.lower_=='shopping']
        if any(t.lemma_ in ('buy','purchase','order') and wearer_of(t) is not True for t in transaction):raise ValueError('Purchasing commands are unsupported. Describe the wearer activity instead; no purchase is performed.')
        event='everyday.shopping'
    elif 'library' in lemmas and lemmas & {'study','revise'}:event='academic.library_study'
    elif 'cafe' in lemmas:event='social.cafe_meetup'
    elif 'coffee' in lemmas and lemmas & {'meet','meeting'}:event='review.social_activity'
    elif lemmas & {'university','academic','educational'} and 'talk' in lemmas:
        event='review.academic_activity'
        if any(t.lemma_=='attend' and actor(t) for t in tokens):roles.add('attendee')
    elif 'office' in lemmas:event='professional.office_day'
    elif 'wedding' in lemmas:event='ceremony.wedding'
    if len(roles)>1:raise ValueError('Different participant roles are stated. Which role will you have at this event?')
    if roles:role=next(iter(roles))
    if event:
        from app.application.recommendation.context_policy_registry import ContextPolicyRegistry
        if not event.startswith('review.') and not ContextPolicyRegistry.load(bundle_id='context_18_v1').binding_for(event):raise ValueError('The event is outside the existing context registry.')
        if event=='academic.presentation' and role not in ('presenter','attendee'):raise ValueError('Will you give the presentation or attend as an audience member?')
        if event=='professional.job_interview' and role not in ('candidate','interviewer'):raise ValueError('Will you be the interview candidate or conduct the interview?')
        query_root=src.root(tokens)
        foreign=lambda t:t.dep_=='nsubj' and t.lower_ not in ('this','these','it','i','we') and t.lemma_ not in src.WHOLE|set(src.ROLES) and (t.head.lemma_ in ('give','present','attend','interview','go','be') or t.pos_=='PROPN')
        if not wearer and any(foreign(t) and not(t.lower_=='you' and t.head==query_root and any(c.pos_=='AUX' for c in query_root.children)) for t in tokens):
            raise ValueError('Is this the wearer activity or an event involving somebody else? Confirm your role.')
        value=dict(version='outfit-review-occasion-1.0.0',original_text=raw[a:b],context=event,role=role,dress_code=None,formality=None,grammar=ASSEMBLY,requirements=[],inferred_dress_code=False)
        if event.startswith('review.'):value['activity_class']=event.removeprefix('review.')
        value['interpretation_sha256']=digest(value);return value
    # The existing activity adapter supplies only broad learned meanings. Its
    # complete event source is retained; no English paraphrase is generated.
    return reader(raw[a:b])


def interpret(goal,occasion,requirements,*,parser=None,compiler=None,occasion_reader=None,classifier=None,proposal_reader=None,condition_compiler=None,occasion_scope=None,wearer_reader=None,conversation=None,event_reader=None,event_anchor_reader=None,_version=VERSION,_axis_reference=False):
    parser=parser or language.parse;compiler=compiler or language.compile_clause;occasion_reader=occasion_reader or language.activity;classifier=classifier or semantics.classify
    sources=dict(goal=goal,occasion=occasion,requirements=requirements)
    result=dict(version=_version,assembly=ASSEMBLY,sources=sources,intents=[],clauses=[],occasions=[],appearance_targets=[],comparison_scopes=[],restrictions=[],unresolved=[],components=[],semantic_evidence=[],retained_evidence_gaps=[],fully_interpreted=False,adapter_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    def span(field,a,b):return dict(field=field,start=a,end=b,text=sources[field][a:b])
    def fail(source,kind,reason):result['unresolved'].append(dict(source=deepcopy(source),kind=kind,reason=reason))
    def refs(raw,tokens,field):
        rows=src.selectors(raw,tokens)
        for r in rows:
            r['source']=span(field,r.pop('start'),r.pop('end'))
            for d in r.get('reference_attributes',[]):d['source']=span(field,d.pop('start'),d.pop('end'))
        return rows
    for field,raw in sources.items():
        if not raw.strip():continue
        try:doc=parser(raw)
        except ValueError:fail(span(field,0,len(raw)),'model_unavailable','The existing local language evidence is unavailable. No interpretation has been invented.');continue
        if len(raw)>3000:fail(span(field,0,len(raw)),'length','Describe a shorter request without dropping conditions.');continue
        for tokens in src.units(raw,doc):
            a,b=src.bounds(tokens);source=span(field,a,b);scenario=occasion_scope(raw,tokens,field) if occasion_scope else None
            base_act='review_question' if scenario else _speech(tokens,field)
            hint=conversation(raw,tokens,field) if conversation and base_act!='hypothetical' else {}
            act=hint.get('speech_act') or base_act;root=src.root(tokens);lemmas={t.lemma_.lower() for t in tokens};words={t.lower_ for t in tokens}
            component=dict(source=source,speech_act=act)
            if hint:component['meaning']=deepcopy(hint)
            result['components'].append(component)
            if act=='annotation':continue
            if act=='uncertain_statement':continue
            if act=='requirement_question':fail(source,'requirement_question','Are you stating a clothing requirement or asking whether one applies? Confirm the actual requirement; a question has not become a prohibition or obligation.');continue
            if act=='hypothetical':fail(source,'conditional','Which condition actually applies? Conditional and exception scenarios remain unresolved; no hypothetical condition has become mandatory.');continue
            # Preserve change restrictions before classifying an appearance aim.
            restricted=[] if hint.get('preserve') or hint.get('decision') else [t for t in tokens if t.lemma_=='keep' or t.lemma_=='replace' and any(p.lemma_=='without' for p in src.ancestors(t))]
            if restricted:
                branch=list(restricted[0].subtree);start=min(t.idx for t in branch)
                if restricted[0].lemma_=='replace':start=min([start,*[p.idx for p in src.ancestors(restricted[0]) if p.lemma_=='without']])
                part=[t for t in tokens if start<=t.idx<=b];members=refs(raw,part,field)
                result['restrictions'].append(dict(source=span(field,start,b),kind='keep_garment',selectors=members,reference_attributes=[],state='pending_inventory_binding' if members else 'unresolved'))
                if not members:fail(span(field,start,b),'garment_reference','Which garment must remain unchanged? Identify it before requesting changes.')
                tokens=[t for t in tokens if t.idx<start]
                while tokens and tokens[-1].lower_ in ('while','without'):tokens.pop()
                if not tokens:continue
                a,b=src.bounds(tokens);source=span(field,a,b);lemmas={t.lemma_.lower() for t in tokens};words={t.lower_ for t in tokens};act=_speech(tokens,field)
            if act in ('requirement','preference'):
                # Retain exact shared compilation as provenance; never use a
                # coarse generation category as the exact reviewer category.
                try:original=compiler(raw[a:b])
                except ValueError:original=None
                document,reason=(condition_compiler or conditions.compile)(raw,tokens,optional=act=='preference')
                if document:
                    result['clauses'].append(dict(source=source,document=document,original_compilation=original,optional=document['optional'] is not None))
                    result['intents'].append(dict(kind='desired_appearance' if document['optional'] else 'clothing_requirement',covered=True,source=source))
                elif original and not refs(raw,tokens,field) and not words & {'if','unless','except'}:
                    result['clauses'].append(dict(source=source,document=original,optional=original.get('optional') is not None));result['intents'].append(dict(kind='clothing_requirement',covered=True,source=source))
                else:fail(source,'requirement',reason)
                continue
            # One complete component owns the event. The old adapter cascade
            # repeatedly selected nested venue fragments and lost the actor.
            event_tokens=[]
            stated_aim=root.lemma_ in ('aim','seek') and any(f=='style' for _,_,f,_ in __import__('app.development.mixed_wardrobe.semantic_typed_source',fromlist=['descriptor_matches']).descriptor_matches(raw[a:b]))
            event_anchor=lemmas & {'presentation','present','interview','shop','shopping','buy','purchase','library','cafe','wedding','office'} or 'coffee' in lemmas and lemmas & {'meet','meeting'} or 'talk' in lemmas and lemmas & {'university','academic','educational'}
            # A purpose complement with non-garment content must not disappear
            # merely because its event noun is outside the role-specific frames.
            # Interpret the complete component through the existing adapter.
            purpose=any(t.lower_ in ('for','to') and t.dep_ in ('prep','mark') and any(c.pos_ in ('NOUN','PROPN') and c.lemma_ not in src.WHOLE|src.CATEGORIES|set(AXES)|{'role','occasion','event'} and not src.selectors(raw,[c]) for c in t.subtree) for t in tokens)
            event_anchor=event_anchor or purpose or bool(event_anchor_reader and event_anchor_reader(raw,tokens))
            if field=='occasion' or act=='statement' and not stated_aim or event_anchor:event_tokens=tokens
            if scenario:event_tokens=scenario['tokens']
            if event_tokens:
                event_tokens=[t for t in event_tokens if a<=t.idx<b]
                ea,eb=src.bounds(event_tokens)
                try:
                    event=(event_reader or _events)(raw,event_tokens,occasion_reader,wearer_reader=wearer_reader)
                    from .activity_occasion import PLANNING,SPEECH
                    terms=[t.lemma_.lower() for t in event_tokens if t.pos_ in ('NOUN','PROPN','VERB') and t.lemma_ not in PLANNING|SPEECH|set(language.REFERENTS)|{'be'}]
                    entry=dict(source=span(field,ea,eb),interpretation=event,source_event_terms=terms)
                    if scenario:entry['framing']=dict(kind='conditional_occasion_question',source=span(field,*scenario['bounds']),authority='scenario_not_clothing_requirement')
                    result['occasions'].append(entry);result['intents'].append(dict(kind='occasion_appearance',covered=True,source=source))
                    if event.get('role_resolution')=='unresolved':fail(entry['source'],'event_role','The occasion is understood. Will you present or attend? Other supported parts of the request can still be assessed.')
                    if field=='occasion' or act=='statement':continue
                except ValueError as error:
                    fail(span(field,ea,eb),'event_role',str(error))
                    if field=='occasion' or act=='statement':continue
            query=tokens
            qlemmas={t.lemma_.lower() for t in query};qwords={t.lower_ for t in query}
            unsupported=next((UNSUPPORTED[t.lemma_] for t in query if t.lemma_ in UNSUPPORTED),None)
            fit=any(t.lemma_=='fit' for t in query) and not ('together' in qwords and qlemmas & set(AXES) or result['occasions'] and qlemmas & {'outing','occasion','event'})
            if unsupported or fit:fail(source,'unsupported',unsupported or 'Physical fit and exact measurements cannot be established from confirmed appearance attributes.');continue
            if qlemmas & {'buy','purchase','order','delete','email','send'}:fail(source,'unsupported_action','This external action is unsupported. Ask about the appearance of clothes you have confirmed instead.');continue
            narrow=any(t.lower_ in ('what','which') and t.head.lemma_ in AXES for t in query) or 'which' in qwords and 'have' in qlemmas
            if narrow:fail(source,'attribute_lookup','Are you asking to identify a garment detail or compare the outfit? Attribute identification is different from appearance coordination.');continue
            members=refs(raw,query,field);targets=src.targets(raw,query);axes={AXES[t.lemma_] for t in query if t.lemma_ in AXES}
            if hint.get('whole_comparison'):members=[]
            if hint.get('targets'):targets=deepcopy(hint['targets'])
            # A versioned source-axis reference survives a noisy lemma/POS on
            # an inflected attribute noun. No external subject is reassigned.
            axis_reference=_axis_reference and src.axis_reference(query,AXES)
            if axis_reference:axes.update(AXES[t.lower_.removesuffix('s')] for t in query if t.lower_.removesuffix('s') in AXES)
            if hint.get('axes') is not None:axes=set(hint['axes'])
            if not members and 'those' in qwords and any(t.pos_=='NUM' for t in query):fail(source,'garment_reference','Which garments do you mean? The unnamed subset has not been assumed to be the complete outfit.');continue
            if event_tokens and result['occasions'] and result['occasions'][-1]['source']['field']==field:axes.add('occasion_appearance')
            if qlemmas & {'appropriate','suitable','suit'} and (result['occasions'] or occasion.strip()):axes.add('occasion_appearance')
            if 'fit' in qlemmas and result['occasions'] and qlemmas & {'outing','occasion','event'}:axes.add('occasion_appearance')
            if qwords & {'plain','patterned'}:axes.add('pattern_relationship')
            if len(members)>=2 and qwords & {'over','under'}:axes.add('layering_relationship')
            improvement=bool(qlemmas & IMPROVE or 'better' in qwords or 'wrong' in qwords)
            if improvement and axes & {'colour_coordination','style_relationship','pattern_relationship'}:axes.add('coordination_improvement')
            if targets:axes|={'improvement','style_transformation' if any(t['kind']=='style' for t in targets) else 'coordination_improvement'}
            elif improvement:axes.add('improvement')
            if stated_aim:
                for start,end,style in language.style_descriptors(raw):
                    if a<=start<end<=b:
                        targets.append(dict(style=style,value=style,direction='absolute',kind='style',mandatory=False,query=True,start=start,end=end));axes.add('desired_appearance')
            # This is semantic support, not a speech-root authorization gate.
            witness=bool(hint.get('witness')) or axis_reference or src.appearance_witness(query) or bool(axes and (members or qlemmas & src.WHOLE or qwords & {'this','these','it'}))
            try:prediction=classifier(raw[a:b])
            except ValueError as error:
                result['retained_evidence_gaps'].append(dict(source=source,reason=str(error)));prediction=None
                if not witness:fail(source,'unevaluated_semantics','No retained MiniLM result exists for this source unit. Its semantic generalization has not been evaluated.');continue
            if prediction is not None and (prediction.get('source')!=raw[a:b] or prediction.get('source_sha256')!=digest(raw[a:b]) or prediction.get('hypotheses_sha256')!=digest(semantics.HYPOTHESES)):raise ValueError('Semantic support belongs to another source or intent contract')
            support=set(prediction['entailed'])-{'unsupported','purchase'} if prediction else set()
            witness=witness or src.appearance_witness(query,semantic_support=bool(support))
            # Semantic support can recognize varied opinion wording about an
            # explicitly named clothing domain. Deixis alone cannot authorize
            # a different concrete subject such as an engine or a rain report.
            witness=witness or bool(support and any(t.pos_=='NOUN' and t.lemma_ in src.WHOLE|src.CATEGORIES|set(AXES) for t in query))
            referent=bool(hint.get('session_reference') or qlemmas & src.CATEGORIES or qlemmas & {'outfit','clothe','clothes','clothing','look','piece','combination'} or members or qwords & {'this','these','it'} or axes or qlemmas & {'wear','dress'} and qlemmas & OPINION)
            if not referent or not witness:fail(source,'appearance_scope','Which confirmed outfit or appearance relationship would you like assessed? The supported meaning is not yet clear.');continue
            if not axes:axes={'general_appearance'}
            for kind in sorted(axes):result['intents'].append(dict(kind=kind,covered=True,source=source))
            for target in targets:
                target['source']=span(field,target.pop('start'),target.pop('end'));target['scope']=dict(kind='members' if members else 'whole_outfit',selectors=deepcopy(members));result['appearance_targets'].append(target)
            result['comparison_scopes'].append(dict(source=source,kinds=sorted(axes),kind='selected_members' if members else 'whole_outfit',selectors=members))
            result['semantic_evidence'].append(dict(source=source,prediction=prediction,source_witness=witness))
    _consistency(result)
    result['fully_interpreted']=not result['unresolved'];result['identity_sha256']=digest(result)
    return validate(result,sources,expected_version=_version)


def _consistency(result):
    def fail(s,kind,text):result['unresolved'].append(dict(source=deepcopy(s),kind=kind,reason=text))
    if result['occasions']:
        for row in result['intents']:
            if row['kind']=='general_appearance':row['kind']='occasion_appearance'
    meanings={(r['interpretation']['context'],r['interpretation']['role'],tuple(r['source_event_terms']) if r['interpretation']['context'].startswith('review.') else ()) for r in result['occasions']}
    if len(meanings)>1:fail(result['occasions'][-1]['source'],'event_conflict','Different activities or participant roles are stated. Which event and role should this review assess?')
    groups=[(r,g) for r in result['clauses'] for g in (r['document'].get('hard_intent') or {}).get('conditions',{}).get('groups',[])]
    def combined(one,two):
        if one['field']!=two['field']:return two
        a=min(one['start'],two['start']);b=max(one['end'],two['end']);raw=result['sources'][one['field']]
        return dict(field=one['field'],start=a,end=b,text=raw[a:b])
    for row,g in groups:
        if g['quantifier']!='exists':continue
        for other,n in groups:
            if n['role']==g['role'] and n['quantifier']=='none' and all(any(p['attribute']==q['attribute'] and set(p['values'])<=set(q['values']) for p in g['conditions']) for q in n['conditions']):fail(combined(row['source'],other['source']),'requirement_conflict','A mandatory condition requires an item that another condition prohibits. Both are retained; which requirement should apply?')
    for i,left in enumerate(result['appearance_targets']):
        for right in result['appearance_targets'][:i]:
            if left.get('value',left.get('style'))==right.get('value',right.get('style')) and left.get('scope')==right.get('scope') and {left['direction'],right['direction']}=={'more','less'}:fail(combined(left['source'],right['source']),'target_conflict','The same appearance target is requested in opposite directions. Which direction do you want? Both original aims remain recorded.')
