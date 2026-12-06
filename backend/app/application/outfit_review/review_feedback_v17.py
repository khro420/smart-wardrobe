"""Consolidated objective presentation; existing evidence/policy comparators reused."""
from . import review_feedback_v152 as baseline, review_request_v15 as language
from .review_feedback_v16 import compare
from .review_feedback_v161 import outcomes, options
from .review_feedback_v162 import category_clarifications, advice_text
from .review_feedback_v141 import join, name
from . import review_reference

VERSION = 'active-review-request-feedback-1.7.0'
POLICY_VERSION = 'review-consolidated-appearance-1.0.0'
INTERVIEW_NOTE = ('The interview type and actual dress code are unspecified. '
    'Smart casual is a provisional convention for an ordinary interview, '
    'not a verified employer or organiser requirement.')


def refine(result):
    assessment=result['review_assessment'];evaluation=assessment['appearance_evaluation']
    presentation=result['presentation'];request=assessment['request']
    for objective in request['review_objectives']:
        if objective['status']=='understood' and objective['axis'] in ('appearance','dress_code','palette_goal','style_goal'):
            evaluation['dimensions'].append(compare(objective,result['assessment']['inventory'],assessment['evidence_references']))
    rows=outcomes(result)
    for row in rows:
        if row['state'] in ('context_dependent','partial'):
            row['state']='unresolved'
    assessment['objective_outcomes']=evaluation['objective_outcomes']=rows
    hard=[r for r in assessment['requirements'] if not r['optional'] and r.get('assessment_purpose')!='inventory_question']
    unmet=any(r['state']=='tension' for r in rows)
    unknown=any(r['state']=='unresolved' for r in rows)
    if any(r['truth'] is False for r in hard):
        summary='A mandatory clothing requirement is not met.'
    elif request['unresolved'] or any(r['truth'] is None for r in hard):
        summary='Some request details need clarification.'
    elif unmet:
        summary='Some requested goals are not achieved.'
        if any(r['state']=='alignment' for r in rows):summary+=' Other assessed goals match.'
    elif unknown:
        summary='Some requested goals remain unresolved.'
    elif rows and any(r['state']=='alignment' for r in rows):
        summary='Your confirmed outfit matches the assessed goals.'
    else:
        summary=presentation['summary']
    if unmet and (request['unresolved'] or any(r['truth'] is not True for r in hard)):
        summary+=' Some requested goals are also not achieved.'
    presentation['summary']=evaluation['overall']=summary
    axes={r['objective'] for r in rows}
    excluded=axes|({'colour'} if 'palette_goal' in axes else set())|({'style'} if 'style_goal' in axes else set())|{'occasion'}
    evaluation['dimensions']=rows+[d for d in evaluation['dimensions'] if d['dimension'] not in excluded]
    messages=category_clarifications(result)
    for row in assessment['requirements']:
        if row['identity_sha256'] in messages:row['text']=messages[row['identity_sha256']]
    for row in [*evaluation['dimensions'],*evaluation.get('clarifications',[])]:
        if row.get('requirement_identity') in messages:row['text']=messages[row['requirement_identity']]
    advice=options(result,rows)
    inventory=result['assessment']['inventory'];refs=assessment['evidence_references']
    for item in advice:
        g=next(g for g in inventory if g['id']==item['garment_ids'][0]);n=inventory.index(g)+1
        colours=review_reference.fact(n,g,'colours',refs)
        item['garment_label']=(join(colours)+' ' if colours and 'multicoloured' not in colours else '')+name(g)
    evaluation['advice']=advice
    if advice:
        improvement=advice_text(advice)
    elif messages:
        improvement=' '.join(messages.values())
    elif request['unresolved']:
        improvement=' '.join(dict.fromkeys(r['reason'] for r in request['unresolved']))
    elif any(r['truth'] is not True for r in hard):
        improvement=presentation['improvement']
    elif unmet:
        improvement='Keep your mandatory details. The requested change overlaps protected information; clarify which other detail may change.'
    elif unknown:
        improvement='Confirm the missing garment colours or styles for the unresolved goal if you can; otherwise keep them Unknown.'
    elif rows:
        improvement='No clothing change is needed for the goals supported by these confirmed details.'
    else:
        improvement=presentation['improvement']
    presentation['improvement']=evaluation['improvement']=improvement
    presentation['explanation']=' '.join(d['text'] for d in evaluation['dimensions'] if d.get('display') is not False)
    if any(d.get('kind')=='provisional_interview_convention' for e in request['occasions'] for d in e['interpretation'].get('shared_proposal',{}).get('analysis',{}).get('context_details',[])):
        evaluation['limitations'].append(INTERVIEW_NOTE)
        presentation['explanation']+=' '+INTERVIEW_NOTE
    result['version']=assessment['version']=VERSION
    from pathlib import Path
    from hashlib import sha256
    source_policy=dict(version=POLICY_VERSION,human_validated=False,
        basis='Existing shared appearance conventions and exact confirmed objectives; no fashion scores',
        base_policy=evaluation.get('source_policy'),
        implementation_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        request_policy_sha256=request.get('intent_policy_sha256'))
    evaluation.update(version=POLICY_VERSION,parent_policy_sha256=evaluation.get('policy_sha256'),
        source_policy=source_policy,policy_sha256=language.digest(source_policy))
    return result


def _build(record,candidate,previous,data,image_sha):
    return refine(baseline._build(record,candidate,previous,data,image_sha,request_reader=language))


def build(record,candidate,previous,data,image_sha,**kwargs):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,previous,data,image_sha))
