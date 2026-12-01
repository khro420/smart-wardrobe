"""Keep an unanswered occasion question ahead of unrelated appearance positives.

No new suitability, scoring or clothing-replacement rules. The historical
assessment remains unchanged; this patch names the missing decision inputs.
"""
from copy import deepcopy
from . import review_feedback_v147 as parent,review_request_v128 as language
from . import review_feedback,review_reference as reference,review_feedback_v141 as natural
from .request_assessment_candidate import CompiledReviewClause
from . import review_conditions

VERSION='active-review-request-feedback-1.4.8'
POLICY_VERSION='review-appearance-heuristics-1.3.4'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,
    basis='Occasion uncertainty takes priority over unrelated appearance positives; existing judgments and advice only')


def evaluate(assessment,inventory,refs,data):
    value=parent.evaluate(assessment,inventory,refs,data)
    request=assessment['request']
    hard=[r for r in assessment['requirements'] if not r['optional']]
    blocked=any(r['truth'] is not True for r in hard)
    unavailable=[r for r in request['unresolved'] if r['kind']=='model_unavailable']
    if unavailable and not blocked:
        value['overall']='The language tools are unavailable on this backend.'
        value['improvement']='Check the local NLP setup and available memory before trying again. Your confirmed clothes are preserved; this is a backend interpretation problem, not a request to reword the occasion.'
        value['clarifications']=[c for c in value['clarifications'] if c.get('source') not in [r['source'] for r in unavailable]]
        value['limitations'].append('The request has not been rejected as unsupported: its language interpretation could not run.')
        value['advice']=[]
    occasion=next((d for d in value['dimensions'] if d['dimension']=='occasion'),None)
    events=request['occasions']
    # Context-dependent, partial and mixed outcomes do not establish suitability.
    # Preserve mandatory failures and genuine request/role ambiguity first.
    if events and occasion and occasion['state'] not in ('positive','tension') and not blocked and not request['unresolved']:
        source=events[-1]['source'];event=events[-1]['interpretation']
        label=event['context'].rsplit('.',1)[-1].replace('_',' ')
        if event['context'].startswith('review.'):
            label='activity you described'
        if label=='academic attendance':label='university day'
        rows=[(n,g) for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','outerwear','one_piece','unknown')]
        known=lambda n,g,f:reference.fact(n,g,f,refs)
        styled=[(n,g) for n,g in rows if known(n,g,'category') and known(n,g,'role') and known(n,g,'style')]
        missing=[(n,g) for n,g in rows if not known(n,g,'style') and known(n,g,'category')]
        unknown_identity=[(n,g) for n,g in rows if not known(n,g,'category') or not known(n,g,'role')]
        details=natural.join('your '+natural.name(g)+' '+natural.be(g)+' '+natural.join(s.replace('_','-') for s in known(n,g,'style')) for n,g in styled)
        described=(details[:1].upper()+details[1:]+'. ') if details else ''
        declared_dress=event.get('dress_code') or (data.get('occasion_review') or {}).get('dress_code')
        if event.get('activity_class')=='athletic_activity':
            expectation='Are you asking about a sporty appearance for this activity, or a specific clothing instruction you were given?'
        elif event['context'] in ('ceremony.wedding','professional.job_interview','review.interview','professional.office_day','academic.presentation') or event.get('activity_class') in ('professional_activity','ceremonial_activity','academic_activity'):
            expectation='What look is expected for the '+label+': relaxed, smart-casual or formal? Were you given any clothing instructions?'
        else:expectation='What setting and look do you have in mind for the '+label+', and have you been given any clothing instructions?'
        if (data.get('occasion_review') or {}).get('intended_style') or any(t.get('style') for t in request.get('appearance_targets',[])):
            expectation='Your stated appearance goal is retained. Are there any separate clothing instructions for the '+label+' that should also be checked?'
        questions=[]
        if unknown_identity:questions.append('Confirm the clothing type and role of the unidentified pieces before judging the whole outfit.')
        if missing:questions.append('Confirm the style of your '+natural.join(natural.name(g) for n,g in missing)+' if you can; leave it Unknown if you cannot.')
        if not declared_dress:questions.append(expectation)
        value['overall']='I cannot yet tell whether this outfit suits the '+label+'.'
        occasion['text']=described+('Your stated '+str(declared_dress).replace('_','-')+' dress guidance is recorded, but the existing assessment has not established a complete event match.' if declared_dress else 'The '+label+' is understood, but its expected appearance and the available garment evidence do not establish a complete match.')
        occasion['display']=True
        occasion['unresolved_inputs']=dict(garment_style_ids=[g['id'] for n,g in missing],garment_identity_ids=[g['id'] for n,g in unknown_identity],occasion_expectations_unverified=not bool(declared_dress))
        clarification=dict(text=' '.join(questions),source=deepcopy(source),kind='occasion_suitability',garment_ids=[g['id'] for n,g in rows],
            evidence_refs=[f'item{n}.{f}' for n,g in styled for f in ('category','role','style') if known(n,g,f)])
        if questions:value['clarifications'].append(clarification)
        # Keep existing evidence-bound, conditional occasion options. Do not
        # let a generic colour/pattern suggestion answer a different question.
        advice=[a for a in value['advice'] if a['dimension']=='occasion' or a['reason']=='Conditional professional appearance option from confirmed relaxed styling']
        if not advice and any(i['kind'] in ('improvement','coordination_improvement','style_transformation') for i in request['intents']):
            advice=value['advice']  # Explicit styling questions still get their separately grounded options.
        value['advice']=advice
        next_step="Check the invitation or organiser's guidance before deciding what to change." if event['context']=='ceremony.wedding' else 'Check the expectations for the '+label+' before deciding what to change.'
        if declared_dress:next_step='Keep the stated '+str(declared_dress).replace('_','-')+' instruction and use the explicit requirement findings to guide any change. A complete event-suitability decision is still unavailable.'
        if missing:next_step='Check the style of your '+natural.join(natural.name(g) for n,g in missing)+' if possible. '+next_step
        if styled and not advice:
            next_step+=' Compare that guidance with the recorded '+natural.join(s.replace('_','-') for n,g in styled for s in known(n,g,'style'))+' styling of your '+natural.join(natural.name(g) for n,g in styled)+'.'
        value['improvement']=next_step+(' '+' '.join(a['text'] for a in advice) if advice else '')
        value['limitations'].append('Colour or style coordination does not settle the unanswered occasion-suitability question. No event dress code or required replacement has been inferred.')
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    value=review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=CompiledReviewClause,requirement_reader=review_conditions)
    value['presentation']['explanation']=' '.join(d['text'] for d in value['review_assessment']['appearance_evaluation']['dimensions'] if d.get('display') is not False)
    return value
