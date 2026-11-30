"""Inactive single-pass recommendation interpretation.

Events and clothing propositions are independent. Ordinary request framing is
not a second grammar to prove. Logical conditions, source binding and ownership
still have explicit contracts. This module never loads or executes a model.
"""
from copy import deepcopy
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import hashlib,json,re,math
from app.application.nlp.compositional_input_v1 import normalize
from app.application.nlp.natural_input_v1 import original_span
from app.domain.value_objects.attribute_conditions import AttributeConditions,digest
from app.domain.value_objects.attribute_selection_evidence import AttributeIntent
from app.application.recommendation.attribute_evidence_policy import AttributeEvidencePolicy
from app.development.mixed_wardrobe import semantic_model
from . import meaning_conditions as clothing,meaning_context as semantic_context

VERSION='recommender-meaning-0.7.10'
ROLE_ALIASES={'applicant':'candidate','candidate':'candidate','interviewee':'candidate','interviewer':'interviewer','presenter':'presenter','attendee':'attendee','audience':'attendee','guest':'guest'}
CONTEXTS=semantic_model.CONTEXTS

def identity():
    files=('meaning.py','meaning_context.py','meaning_conditions.py','meaning_dialogue.py','turn_execution.py','soft_selection.py')
    from app.application.recommendation.attribute_support import identity as attributes
    return hashlib.sha256(b''.join(name.encode()+b'\0'+Path(__file__).with_name(name).read_bytes()+b'\0' for name in files)+attributes().encode()).hexdigest()

def prepare(raw,doc):
    if doc.text!=normalize(raw)['normalized_text']:raise ValueError('Changed source document')
    # Neither NLI input nor its availability depends on a clothing parser.
    return dict(source_sha256=digest(raw),normalized_sha256=digest(doc.text),premise=doc.text,contexts=deepcopy(CONTEXTS),model_identity=semantic_model.identity())

def validate_evidence(raw,doc,evidence):
    if evidence is None:return None
    p=prepare(raw,doc)
    if evidence['source_sha256']!=p['source_sha256'] or evidence['normalized_sha256']!=p['normalized_sha256'] or evidence['model_identity']!=p['model_identity'] or evidence['premise']!=doc.text:raise ValueError('Changed model/source evidence')
    if evidence['identity_sha256']!=digest({k:v for k,v in evidence.items() if k!='identity_sha256'}):raise ValueError('Changed observed probabilities')
    if set(evidence['context_probabilities'])!=set(CONTEXTS):raise ValueError('Incomplete context observation')
    for row in evidence['context_probabilities'].values():
        if len(row)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in row) or abs(sum(row)-1)>1e-5:raise ValueError('Invalid context observation')
    return evidence

@lru_cache(None)
def domain():
    from app.application.recommendation.context_policy_registry import ContextPolicyRegistry
    from app.application.nlp.conversational_attribute_interpreter import ConversationalAttributeInterpreter
    registry=ContextPolicyRegistry.load(bundle_id='context_18_v1')
    return registry,ConversationalAttributeInterpreter().language['contexts']

@lru_cache(None)
def companion_nouns():
    values=json.loads((Path(__file__).parents[2]/'application/nlp/config/context_grammar.v2.json').read_text())['companions']
    return {v[:-1] if v.endswith('s') else v for v in values}|set(values)

def _governor(t):return clothing.predicate(t)


def reported_code(doc):
    """Extract the existing grammar's named codes as user statements only."""
    markers=[t for t in doc if t.lemma_=='code' and any(c.lemma_=='dress' for c in t.children)]
    if not markers:return None,[],set()
    aliases=json.loads((Path(__file__).parents[2]/'application/nlp/config/context_grammar.v2.json').read_text())['dress_codes']
    observations=[];excluded=set();issues=[]
    for marker in markers:
        verb=_governor(marker);found=[]
        for phrase,value in aliases.items():
            for match in re.finditer(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',doc.text):
                ts=[t for t in doc if match.start()<=t.idx<t.idx+len(t)<=match.end()]
                if not ts:continue
                t=ts[-1];direct=t.head==marker
                owner=_governor(t)
                direct=direct or owner is not None and owner==verb and marker.dep_ in ('nsubj','nsubjpass') and any(n.dep_ in ('acomp','attr') for n in [t,*t.ancestors] if n!=owner)
                if direct:found.append(dict(value=value,start=match.start(),end=match.end(),source='user_statement'));excluded.update(t.i for t in ts)
        found=[r for r in found if not any(r!=s and s['start']<=r['start'] and r['end']<=s['end'] for s in found)]
        if not found or _negative(marker):issues.append(dict(field='condition',kind='genuine_ambiguity',code='dress_code_not_established',message='What dress code was actually specified? I have kept your other clothing details.'))
        else:observations.extend(found)
    values={r['value'] for r in observations}
    if len(values)>1:issues.append(dict(field='condition',kind='genuine_ambiguity',code='multiple_reported_dress_codes',message='Which of the stated dress codes should this outfit follow?'))
    return observations[0] if len(values)==1 else None,issues,excluded

def _negative(t):
    if clothing.contrast_alternative(t):return True
    for n in [t,*t.ancestors]:
        if n.lemma_=='forget' and not clothing.negated(n):return True
        if n.pos_ in ('VERB','AUX'):
            return clothing.negated(n)
        if any(c.lower_=='no' for c in n.children):return True
    return False

def _roles(doc,context):
    allowed={'academic.presentation':{'presenter','attendee'},'professional.job_interview':{'candidate','interviewer'},'ceremony.wedding':{'guest'}}.get(context,set())
    found=[]
    for t in doc:
        if _negative(t):continue
        role=ROLE_ALIASES.get(t.lemma_)
        direct=t.dep_ in ('attr','appos','ROOT') or t.dep_=='pobj' and t.head.lemma_ in ('as','in') or role=='attendee' and t.lemma_=='audience'
        owned_position=any(c.dep_ in ('nsubj','nsubjpass') and c.lemma_ in ('role','position','seat','place','turn') and any(p.dep_=='poss' and p.lower_ in ('my','our') for p in c.children) for n in t.ancestors if n.pos_ in ('AUX','VERB') for c in n.children)
        if role in allowed and direct and (clothing.agent(t) is not False or owned_position):found.append((role,t))
        if context=='academic.presentation' and t.pos_=='VERB' and clothing.agent(t) is True:
            if t.lemma_ in ('give','present','speak'):found.append(('presenter',t))
            if t.lemma_ in ('attend','watch','listen'):found.append(('attendee',t))
        if context=='professional.job_interview' and t.pos_=='VERB' and t.lemma_=='interview':
            if any(c.dep_ in ('dobj','obj') and c.lower_ in clothing.FIRST for c in t.children):found.append(('candidate',t))
        member_actor=t.dep_=='pcomp' and t.head.pos_=='ADP' and t.head.lemma_ in ('on','in') and t.head.head.lemma_=='be' and clothing.agent(t.head.head) is True
        if context=='professional.job_interview' and t.pos_=='VERB' and (clothing.agent(t) is True or member_actor):
            if t.lemma_=='apply' and not any(c.dep_ in ('dobj','obj') for c in t.children):found.append(('candidate',t))
            if t.lemma_=='interview':found.append(('candidate' if any(c.dep_ in ('auxpass','nsubjpass') for c in t.children) else 'interviewer',t))
            if t.lemma_=='conduct' and any(c.lemma_=='interview' for c in t.children):found.append(('interviewer',t))
            if any(c.lemma_ in ('applicant','candidate') and c.dep_ in ('dobj','obj') for c in t.children):found.append(('interviewer',t))
    return found

def role_meaning(doc,context):
    tokens=list(doc);problems=[]
    roles=_roles(doc,context);values={r for r,t in roles}
    excluded_roles={ROLE_ALIASES[t.lemma_] for t in tokens if t.lemma_ in ROLE_ALIASES and _negative(t)}
    if context=='professional.job_interview' and any(t.lemma_=='apply' and clothing.agent(t) is True and not any(c.dep_ in ('dobj','obj') for c in t.children) and _negative(t) for t in tokens):excluded_roles.add('candidate')
    if values & excluded_roles:problems.append(dict(field='role',kind='genuine_ambiguity',code='contradictory_participant_role',choices=sorted(values)))
    if len(values)>1:problems.append(dict(field='role',kind='genuine_ambiguity',code='conflicting_participant_roles',choices=sorted(values)))
    role=next(iter(values)) if len(values)==1 else 'unspecified'
    if context=='ceremony.wedding':
        wedding=[t for t in tokens if t.lemma_ in ('wedding','marry')]
        if any(t.lemma_=='marry' and clothing.agent(t) is not False or any(c.dep_=='poss' and c.lower_ in ('my','our') for n in [t,*t.ancestors] for c in n.children) for t in wedding):problems.append(dict(field='occasion',kind='implementation_limit',code='non_guest_wedding_policy_unavailable'))
        elif role=='unspecified':
            # A wedding alone does not supply the wearer's role.
            problems.append(dict(field='role',kind='genuine_ambiguity',code='wedding_role_not_supplied',choices=['guest']))
    if context in ('academic.presentation','professional.job_interview') and role=='unspecified' and not values:
        explicit_role=any(t.lemma_ in ROLE_ALIASES and any(c.dep_=='poss' and c.lower_ in ('my','our') for n in t.ancestors for c in n.children) for t in tokens)
        problems.append(dict(field='role',kind='implementation_limit' if explicit_role else 'genuine_ambiguity',code='role_relation_not_resolved' if explicit_role else 'participant_role_not_supplied',choices=['presenter','attendee'] if context=='academic.presentation' else ['candidate','interviewer']))
    return dict(role=role,excluded_roles=sorted(excluded_roles),role_spans=[dict(start=t.idx,end=t.idx+len(t),text=t.text) for r,t in roles if r==role]),problems


def event_meaning(doc,evidence,*,parent_context=None):
    registry,patterns=domain();text=doc.text;tokens=list(doc);mentions=[];problems=[];revoked=set()
    def add(context,parts,authority):
        if not parts:return
        anchor=parts[-1]
        if context=='professional.workplace_meeting' and len(parts)==1 and anchor.lemma_=='meet' and anchor.pos_=='VERB':return
        if _negative(anchor):revoked.add(context);return
        # An adjective on a garment does not establish the wearer's activity.
        path=list(anchor.ancestors)
        if any(a.i in clothing.nominal_heads(text,doc) for a in path) and not any(a.pos_=='ADP' and a.lemma_=='for' for a in path):return
        row=dict(context=context,start=min(t.idx for t in parts),end=max(t.idx+len(t) for t in parts),authority=authority,anchor=anchor.i,specificity=len({t.lemma_ for t in parts if t.pos_ in ('NOUN','PROPN','VERB')}))
        if not any(r['context']==context and r['start']==row['start'] and r['end']==row['end'] for r in mentions):mentions.append(row)
    functions={'a','an','the','at','in','on','for','to','with','my','our','is','as','and'}
    # The existing domain vocabulary supplies concepts, not sentence templates.
    for s in registry.situations:
        if s.identifier not in CONTEXTS:continue
        for phrase in s.phrases:
            words=set(re.findall('[a-z]+',phrase))-functions
            if not words:continue
            for last in tokens:
                window=[t for t in tokens if max(0,last.i-9)<=t.i<=last.i and not any(p.text in ('.',';') for p in tokens if t.i<p.i<last.i)]
                parts=[next((t for t in window if w in (t.lower_,t.lemma_.lower())),None) for w in words]
                if all(t is not None for t in parts):add(s.identifier,parts,'registered_concept')
    for context,expressions in patterns.items():
        if context not in CONTEXTS:continue
        for expression in expressions:
            for m in re.finditer(r'(?<!\w)(?:'+expression+r')(?!\w)',text,re.I):add(context,[t for t in tokens if m.start()<=t.idx<t.idx+len(t)<=m.end()],'registered_concept')
    lemmas={t.lemma_ for t in tokens}
    # Restore existing source-ontology aliases (used by the original event
    # assembler). A neutral NLI judgment about a question is not evidence that
    # the stated event noun should disappear from the request.
    for context,words in [('leisure.cinema_outing',{'movie','film'}),('professional.job_interview',{'interview'}),('academic.presentation',{'presentation'})]:
        for t in tokens:
            if t.lemma_ in words:add(context,[t],'existing_ontology_alias')
    if lemmas & {'study','revise','revision'} and 'library' in lemmas:
        add('academic.library_study',[t for t in tokens if t.lemma_ in ('study','revise','revision','library')],'existing_ontology_relation')
    for t in tokens:
        if t.lemma_=='work' and t.pos_=='NOUN' and t.head.lemma_=='for':add('professional.office_day',[t],'existing_work_context')
    # These are the Reviewer's established event distinctions, without its
    # review-only categories or a second interpretation cascade.
    if lemmas & {'present','presentation','presenter','talk'} and lemmas & {'university','college','campus','academic'}:
        add('academic.presentation',[t for t in tokens if t.lemma_ in ('present','presentation','presenter','talk')],'registered_event')
    if 'interview' in lemmas and lemmas & {'job','employment','applicant','candidate','interviewer'}:
        add('professional.job_interview',[t for t in tokens if t.lemma_=='interview'],'registered_event')
    facet_pairs={frozenset(pair) for pair in [('social.date','social.meal'),('social.meal','social.birthday_gathering')]}
    mentions=[r for r in mentions if not any(s['context']!=r['context'] and frozenset((s['context'],r['context'])) not in facet_pairs and s['start']<=r['start'] and r['end']<=s['end'] and s['specificity']>r['specificity'] for s in mentions)]
    # Discard venue/general matches only when they describe the same event.
    for general,specific in [('everyday.academic_attendance','academic.presentation'),('professional.office_day','professional.workplace_meeting'),('professional.workplace_meeting','academic.group_study')]:
        specifics=[r for r in mentions if r['context']==specific]
        for r in list(mentions):
            if r['context']!=general:continue
            if general=='professional.workplace_meeting' and r['specificity']>1:continue
            between=lambda s:[t for t in tokens if min(r['start'],s['start'])<t.idx<max(r['end'],s['end'])]
            if specifics and any(not any(t.lower_ in ('then','before','after','both') or t.dep_=='conj' and t.pos_=='VERB' for t in between(s)) for s in specifics):mentions.remove(r)
    # The original context ontology uses a casual outing as a fallback. A
    # specific purpose on the same event is not a second occasion.
    for r in list(mentions):
        if r['context']!='everyday.casual_outing':continue
        for s in mentions:
            if s['context']==r['context']:continue
            between=[t for t in tokens if min(r['start'],s['start'])<t.idx<max(r['end'],s['end'])]
            if _governor(tokens[r['anchor']])==_governor(tokens[s['anchor']]) and not any(t.dep_ in ('cc','conj') or t.lower_ in ('then','before','after','both') for t in between):mentions.remove(r);break
    contexts={r['context'] for r in mentions}
    # Approved date/meal and meal/birthday facets remain a single occasion
    # only when the source nouns are grammatically one event.
    facets=[]
    for primary,secondary,facet in [('social.date','social.meal','meal:dinner'),('social.meal','social.birthday_gathering','celebration:birthday')]:
        if primary in contexts and secondary in contexts:
            a=[tokens[r['anchor']] for r in mentions if r['context']==primary];b=[tokens[r['anchor']] for r in mentions if r['context']==secondary]
            alternatives=any(any(t.lower_=='or' for t in doc[min(x.i,y.i)+1:max(x.i,y.i)]) for x in a for y in b)
            if not alternatives and any(x.head==y or y.head==x or _governor(x)==_governor(y) for x in a for y in b) and not any(t.lower_ in ('then','before','after','both') for t in tokens):contexts.remove(secondary);mentions=[r for r in mentions if r['context']!=secondary];facets.append(facet)
    if len(contexts)>1:
        problems.append(dict(field='occasion',kind='implementation_limit',code='multiple_occasions',context_alternatives=sorted(contexts)))
        for r in mentions:r.pop('anchor',None)
        return dict(context=None,role='unspecified',mentions=mentions,facets=facets,occasion_requested=True,unresolved_context=True,context_proposals=[]),problems
    context=next(iter(contexts),None)
    role_tokens=[t.i for _,t in _roles(doc,context or parent_context)]
    scopes=semantic_context.scopes(doc,_negative,parent_context=context or parent_context,role_tokens=role_tokens,person_nouns=companion_nouns())
    if context is None and evidence and scopes:
        scores=evidence['context_probabilities'];ranked=sorted((k for k in scores if k not in revoked),key=lambda k:-scores[k][1]);winner=ranked[0] if ranked else None
        meaningful=[tokens[s['anchor']] for s in scopes]
        if winner and scores[winner][1]>=.55 and (len(ranked)==1 or scores[winner][1]-scores[ranked[1]][1]>=.08):
            context=winner
            add(context,meaningful,'pretrained_semantic_observation')
    unresolved=semantic_context.uncovered(scopes,mentions)
    if context is None and not unresolved and parent_context and parent_context not in revoked:context=parent_context
    if context is None and revoked:problems.append(dict(field='occasion',kind='implementation_limit',code='replacement_occasion_not_established'))
    proposals=semantic_context.proposals(evidence,registry,revoked) if unresolved and not context else []
    if unresolved:
        problems.append(dict(field='occasion',kind='implementation_limit',code='occasion_needs_confirmation',message='Please confirm the intended occasion. Any options below are suggestions, not confirmed interpretations. Your clothing requirements and preferences are kept.',choices=[p['context'] for p in proposals],choice_labels={p['context']:p['label'] for p in proposals},unresolved_spans=[dict(text=s['text']) for s in unresolved]))
        context=None
    role,role_issues=role_meaning(doc,context);problems.extend(role_issues)
    for r in mentions:r.pop('anchor',None)
    return dict(context=context,mentions=mentions,facets=facets,occasion_requested=bool(scopes or mentions or revoked),unresolved_context=bool(unresolved),context_proposals=proposals,unresolved_scopes=unresolved,**role),problems

def _document(raw,doc,conditions,event,evidence):
    from app.domain.value_objects.structured_outfit_request import StructuredOutfitRequest
    from app.domain.value_objects.general_context_request import GeneralContext,GeneralContextRequest,ContextSlot,SourceSpan
    from app.application.recommendation.context_bundle import ContextBundle
    from app.application.recommendation.general_context_evaluator import EvaluatorSpecification
    from app.development.mixed_wardrobe.interview_default import MESSAGE
    mapping=normalize(raw);context=event['context'];request=StructuredOutfitRequest();effective=request;default=None
    if context:
        registry,_=domain();s=next(s for s in registry.situations if s.identifier==context);bundle=ContextBundle.load('context_18_v1')
        ranges=[(r['start'],r['end']) for r in event['mentions'] if r['context']==context] or [(0,len(doc.text))]
        slot=lambda v,ss:ContextSlot() if v is None else ContextSlot('Known',(v,),tuple(SourceSpan(**original_span(mapping,a,b)) for a,b in ss))
        fields=dict(situation=slot(context,ranges),activity=slot(s.activity,ranges),venue=slot(s.venue,ranges),role=slot(event['role'],[(r['start'],r['end']) for r in event.get('role_spans',[])] or ranges) if event['role']!='unspecified' else ContextSlot())
        if event.get('reported_dress_code'):
            code=event['reported_dress_code'];fields['dress_code']=slot(code['value'],[(code['start'],code['end'])])
        if event['facets']:fields['facets']=ContextSlot('Known',tuple(event['facets']),tuple(SourceSpan(**original_span(mapping,a,b)) for a,b in ranges))
        frame=GeneralContext(raw,version='general-context-1.1.0',bundle_id='context_18_v1',grammar_sha256=bundle.record['grammar_sha256'],taxonomy_sha256=bundle.record['taxonomy_sha256'],**fields)
        request=GeneralContextRequest(occasion=s.projection_occasion,formality=event.get('reported_dress_code',{}).get('value'),context=frame);effective=request
        if context=='professional.job_interview' and not event.get('reported_dress_code'):
            effective=replace(request,formality='smart_casual');plan=EvaluatorSpecification.current('context_18_v1',interview_default=True).construct().plan(effective)
            default=dict(version='interview-appearance-default-1.0.0',inferred=True,origin='approved_policy_default',effective_formality='smart_casual',verified_dress_code=False,message=MESSAGE,policy_binding=plan.binding.identifier,policy_version=plan.binding.policy_version,predicate=plan.predicate.identifier)
    hard=AttributeIntent.capture(doc.text,None,AttributeConditions.from_dict(conditions['conditions']),conditions['spans'],identity(),AttributeEvidencePolicy.load().sha256).to_dict() if conditions['conditions'] else None
    value=dict(version=VERSION,grammar_version=VERSION,grammar_sha256=identity(),normalization=mapping,request=request.to_dict(),hard_intent=hard,optional=None,soft_wishes=deepcopy(conditions['wishes']),research_only=True,publication='withheld',source_evidence=deepcopy(evidence),event_provenance=deepcopy(event),original_hard_spans=[{**s,**original_span(mapping,s['start'],s['end'])} for s in conditions['spans']])
    if default:value.update(evaluation_request=effective.to_dict(),interview_default=default)
    value['revision']=digest(value);return value


def execution_context_issue(document):
    if not document['request'].get('context'):return None
    from app.application.recommendation.attribute_preference_codec import restore_request
    from app.application.recommendation.general_context_evaluator import EvaluatorSpecification
    inferred=bool(document.get('interview_default',{}).get('inferred'))
    spec=EvaluatorSpecification.current('context_18_v1',interview_default=True) if inferred else EvaluatorSpecification.current('context_18_v1')
    plan=spec.construct().plan(restore_request(document.get('evaluation_request',document['request'])))
    if plan.available:return None
    code='reported_code_policy_unavailable' if document['event_provenance'].get('reported_dress_code') else 'context_policy_unavailable'
    return dict(field='condition',kind='implementation_limit',code=code,policy_reason=plan.reason,message='The intended occasion is recorded, but the current recommendation policies cannot assess all its stated requirements. Your clothing conditions are preserved.')


def select_outfit(catalog,document,wearer,wishes,**options):
    if document.get('event_provenance',{}).get('unresolved_context'):raise ValueError('An unresolved occasion cannot execute selection')
    from .soft_selection import select
    return select(catalog,document,wearer,wishes,**options)


def explain_issues(issues):
    for issue in issues:
        message={
            'role':'Which role will you have at this occasion?',
            'occasion':'I retained the occasion information, but cannot yet apply one verified occasion policy to the whole request.',
            'condition':'I retained the understood clothing details. This condition needs clarification or is not supported yet.',
            'action':'I can recommend clothes from this wardrobe, but cannot perform the requested external action.',
            'ownership':'I can only use the authorized wardrobe.',
            'request':'I could not identify a supported outfit recommendation request.'
        }.get(issue['field'],'This part of the request is not resolved.')
        if issue['kind']=='contradictory_requirements':message='These clothing conditions conflict. Which condition should change? Your earlier request is preserved.'
        elif issue['field']=='role' and issue['kind']=='implementation_limit':message='I retained the occasion, but could not bind the stated role reliably. Please restate your role.'
        issue.setdefault('message',message)
        issue.setdefault('choices',[])
    return issues

def interpret(raw,doc,*,evidence=None,parent_context=None,references=(),preference_axes=(),retained_conditions=(),retained_wishes=()):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>500:raise ValueError('Invalid source length')
    prepare(raw,doc);validate_evidence(raw,doc,evidence)
    event,issues=event_meaning(doc,evidence,parent_context=parent_context)
    for issue in issues:
        if issue['code']=='occasion_needs_confirmation':issue['unresolved_spans']=[original_span(normalize(raw),s['start'],s['end']) for s in event['unresolved_scopes']]
    code,code_issues,excluded=reported_code(doc);issues.extend(code_issues)
    if code:
        event['reported_dress_code']=code
        if not event['context']:issues.append(dict(field='occasion',kind='implementation_limit',code='dress_code_needs_supported_context',message='The stated dress code is preserved; first confirm the occasion it applies to.'))
    heads=clothing.nominal_heads(doc.text,doc)
    for marker in doc:
        if marker.lower_ not in ('if','unless','except'):continue
        branch=list(marker.head.subtree)
        if any(t.i in heads for t in branch):
            excluded.update(t.i for t in marker.sent)
            issues.append(dict(field='condition',kind='implementation_limit',code='conditional_clothing_not_representable',source=dict(start=marker.idx,end=marker.idx+len(marker),text=marker.text)))
    denied_actions={t.i for verb in doc if verb.lemma_ in clothing.EXTERNAL_ACTIONS and clothing.negated(verb) for t in verb.subtree if clothing.predicate(t)==verb}
    excluded.update(denied_actions)
    condition=clothing.extract(doc,references=references,excluded=excluded,preference_axes=preference_axes,retained_conditions=retained_conditions,retained_wishes=retained_wishes);issues.extend(condition['issues'])
    from app.application.outfit_review.review_request_consolidated import UNSUPPORTED
    for t in doc:
        if t.i in denied_actions:continue
        if t.lemma_ in UNSUPPORTED or t.lemma_ in ('guarantee','certify','repel'):
            issues.append(dict(field='condition',kind='implementation_limit',code='unverified_physical_requirement',source=dict(start=t.idx,end=t.idx+len(t),text=t.text)))
        if clothing.external_action(t):
            issues.append(dict(field='action',kind='implementation_limit',code='unsupported_external_action',source=dict(start=t.idx,end=t.idx+len(t),text=t.text)))
        if t.lemma_=='wardrobe' and any(c.dep_=='poss' and c.lower_ not in ('my','our') for c in t.children):issues.append(dict(field='ownership',kind='implementation_limit',code='foreign_wardrobe_request'))
        if t.lemma_ in ('account','wardrobe','profile') and any(c.lower_ in ('another','other') and c.dep_ in ('det','amod') or c.dep_=='poss' and c.lower_ not in ('my','our') for c in t.children) and any(n.pos_=='ADP' and n.lemma_=='from' for n in t.ancestors):
            issues.append(dict(field='ownership',kind='implementation_limit',code='foreign_source_request',source=dict(start=t.idx,end=t.idx+len(t),text=t.text)))
        untracked=t.lemma_ in semantic_model.GARMENTS or t.lemma_ in ('footwear','shoe','boot','sandal','sock') and (any(a.i in heads for a in t.ancestors) or clothing.predicate(t) is not None and clothing.predicate(t).lemma_ in ('need','want','wear','include','recommend','choose'))
        if t.pos_=='NOUN' and untracked and t.i not in heads and not(t.lemma_=='dress' and t.head.lemma_=='code'):issues.append(dict(field='condition',kind='implementation_limit',code='category_outside_registered_taxonomy',source=dict(start=t.idx,end=t.idx+len(t),text=t.text)))
    known=dict(context=dict(situation=event['context'],role=event['role']) if event['context'] else None,events=event['mentions'],hard_conditions=condition['conditions'],wishes=condition['wishes'])
    if code:known['reported_dress_code']=deepcopy(code)
    if not issues:
        problem=execution_context_issue(_document(raw,doc,condition,event,evidence))
        if problem:issues.append(problem)
    if not event['context'] and not event.get('occasion_requested') and not condition['conditions'] and not condition['wishes'] and not condition['garment_indices'] and not any(t.lemma_ in clothing.WHOLE and t.i not in denied_actions for t in doc):issues.append(dict(field='request',kind='implementation_limit',code='outside_recommendation_scope'))
    explain_issues(issues)
    value=dict(version=VERSION,status='pending' if issues else 'ready',selection_permitted=not issues,raw=raw,known=known,issues=issues,document=None,research_only=True,publication='withheld')
    value['source_conditions']=condition;value['event']=event
    if not issues:value['document']=_document(raw,doc,condition,event,evidence)
    return value
