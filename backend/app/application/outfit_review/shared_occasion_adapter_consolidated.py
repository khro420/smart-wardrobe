"""Reviewer framing over the same executable, source-bound occasion interpreter."""
from copy import deepcopy
from . import review_source as src,review_conversation as conversation
from .review_request import digest
from app.application.recommendation.shared_occasion_policy import appearance
from app.development.mixed_wardrobe import semantic_consolidated as shared
from app.domain.value_objects.attribute_conditions import AttributeRequestError

def activity_source(raw,tokens):
    """Source substring only. The Review assembler retains query/clothing units."""
    root=src.root(tokens);lemmas={t.lemma_ for t in tokens}
    whole=any(t.lemma_ in src.WHOLE or t.lower_ in ('this','these','it') for t in tokens)
    selectors=src.selectors(raw,tokens)
    owned_subject=any(t.dep_ in ('nsubj','nsubjpass') and t.head==root
        and any(m['start']<=t.idx<t.idx+len(t)<=m['end'] for m in selectors)
        and any(c.dep_=='poss' and c.lower_ in ('my','our') for c in t.children) for t in tokens)
    question=root.lemma_ in ('be','suit','work','look','match','fit','contain','go') and (whole or owned_subject)
    if question:
        if any(t.dep_=='neg' or t.lower_ in ('if','unless','might','maybe') for t in tokens):raise ValueError('Clarify the non-asserted occasion; it is not an activity instruction.')
        purposes=[t for t in tokens if t.dep_=='prep' and t.lemma_=='for' and t.head.lemma_ in ('be','suitable','appropriate','outfit','work','suit','fit','shirt','top','trousers','clothes','clothing')]
        if len(purposes)!=1:raise ValueError('State one outfit occasion; none was inferred from clothing alone.')
        nodes=[t for t in purposes[0].subtree if t!=purposes[0] and not t.is_punct]
        if not nodes:raise ValueError('State the activity after the occasion question.')
        a,b=src.bounds(nodes);return raw[a:b],a,b
    a,b=src.bounds(tokens);return raw[a:b],a,b

def events(raw,tokens,reader=None,wearer_reader=None):
    if any(t.is_quote for t in tokens):raise ValueError('Quoted occasions do not establish the wearer activity.')
    text,a,b=activity_source(raw,tokens)
    nodes=[t for t in tokens if a<=t.idx and t.idx+len(t)<=b]
    lemmas={t.lemma_ for t in nodes}
    if 'interview' in lemmas and lemmas & shared.source.INTERVIEW_SPECIALISTS:
        raise ValueError('Which specialist interview and actual clothing instructions apply? The ordinary interview convention has not been substituted.')
    projected=nodes[0].doc[nodes[0].i:nodes[-1].i+1].as_doc()
    full_a,full_b=src.bounds(tokens)
    query=dict(text=raw[full_a:full_b],activity_start=a-full_a,activity_end=b-full_a) if (a,b)!=(full_a,full_b) else None
    trace={}
    try:
        proposal=shared.propose(text,feature='reviewer',parsed_doc=projected,diagnostics=trace,query_source=query);analysis=shared.checked_analysis(text,proposal,feature='reviewer',parsed_doc=projected,query_source=query)
    except AttributeRequestError as error:
        # Preserve legitimate review-only broad appearance domains. This is
        # explicitly NOT a second attempt at a failed supported shared context.
        unavailable={'semantic_clarification_required','semantic_context_clarification'}
        lemmas={t.lemma_ for t in tokens}
        broad='context' in trace and trace.get('rule_context',trace.get('context','none'))=='none'
        generic_interview='interview' in lemmas and not lemmas & {'job','employment','employer','applicant'}
        if error.reason in unavailable and generic_interview:
            from . import review_request_consolidated as assembler
            value=dict(version='outfit-review-occasion-1.0.0',original_text=text,context='review.interview',role='unspecified',activity_class='interview',dress_code=None,formality=None,requirements=[],inferred_dress_code=False,grammar='shared-interview-type-unverified-1.0.0')
            value['interpretation_sha256']=digest(value)
            return value
        if (error.reason in unavailable and (broad or generic_interview)) or error.reason=='semantic_spectator_activity_clarification' or error.reason=='semantic_specialist_activity_unavailable' and lemmas & {'swim','swimming'} and not lemmas & {'safe','safety','performance','protect','protection','swimwear','required','require'}:
            value=conversation.events(raw,tokens,reader,wearer_reader=wearer_reader)
            if value.get('activity_class')=='athletic_activity' and value['role']!='spectator' and not shared.activity_scope.semantic_scope(projected,'activity.sports_exercise'):
                raise ValueError('The predicted physical activity conflicts with the source wording. Clarify the intended activity; no exercise policy has been applied.')
            return value
        messages={
            'semantic_context_ownership':"This describes another person's activity. State the occasion for the wearer of this outfit.",
            'semantic_specialised_wedding_role':'Specialised wedding attire is outside the guest appearance policy. State any actual clothing instructions; no guest role has been assumed.',
            'semantic_specialist_activity_unavailable':'Appearance labels cannot verify specialist clothing, protective equipment or technical activity requirements.',
            'semantic_context_clarification':'Please name or clarify the activity. The semantic evidence did not establish one supported occasion.',
            'semantic_unsupported_formalwear':'Black-tie and specialised formalwear requirements are not supported. No ordinary party or wedding-guest match has been substituted.',
            'semantic_context_collision':'The request describes competing activities. Which occasion should this outfit be assessed for?',
            'semantic_unsupported_requested_action':'Buying or ordering clothes is not supported. Ask about the clothes you have confirmed.',
        }
        raise ValueError(messages.get(error.reason,'The complete occasion wording could not be verified. Clarify the activity without dropping any clothing conditions.')) from error
    context=analysis['context']
    if context=='none':raise ValueError('No occasion is stated; appearance-only requests do not acquire one.')
    role=analysis['role'];stated_code=next((x['value'] for x in analysis['appearance'] if x['slot'] in ('dress_code','formality')),None);rule=appearance(context,role,stated_code)
    if rule is None:raise ValueError('The stated role or dress-code expectation has no supported appearance policy.')
    resolution=analysis['context_resolution']
    classes={'activity.sports_exercise':'athletic_activity','ceremony.wedding':'ceremonial_activity','professional.job_interview':'professional_activity','professional.office_day':'professional_activity','professional.workplace_meeting':'professional_activity','academic.presentation':'academic_activity','academic.library_study':'academic_activity','academic.group_study':'academic_activity','everyday.academic_attendance':'academic_activity','travel.journey':'travel_activity','leisure.city_sightseeing':'travel_activity'}
    value=dict(version='outfit-review-shared-occasion-1.0.0',original_text=text,context=context,role=role,dress_code=next((x['value'] for x in analysis['appearance'] if x['slot']=='dress_code'),None),formality=next((x['value'] for x in analysis['appearance'] if x['slot']=='formality'),None),requirements=[],inferred_dress_code=False,grammar=shared.GRAMMAR,
        activity_class=classes.get(context,'social_activity'),appearance_policy=rule,role_assumption=rule['assumed_role'],role_is_explicit=role!='unspecified',shared_proposal=proposal,provenance=resolution['provenance'],fallback_invoked=resolution['fallback_invoked'],source_projection=dict(start=a,end=b,text=text),feature_intent='assess_confirmed_outfit')
    value['interpretation_sha256']=digest(value);return value


from .occasion import Occasion
from typing import Literal
from pydantic import Field
class SharedReviewOccasion(Occasion):
    version:Literal['outfit-review-shared-occasion-1.0.0']='outfit-review-shared-occasion-1.0.0'
    activity_class:str
    appearance_policy:dict
    role_assumption:str|None
    role_is_explicit:bool
    shared_proposal:dict
    provenance:str
    fallback_invoked:bool
    source_projection:dict
    feature_intent:Literal['assess_confirmed_outfit']='assess_confirmed_outfit'
