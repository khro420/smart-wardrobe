"""Versioned multi-garment occasion advice; only confirmed facts are used."""
from copy import deepcopy
from . import review_feedback_v15 as parent,review_request_v132 as language,review_reference as reference
from .review_feedback_v141 import join,name

VERSION='active-review-request-feedback-1.5.2'
POLICY_VERSION='review-activity-category-appearance-1.0.2'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,
    basis='Conditional category options for all confirmed occasion-style mismatches; no owned alternatives or actual dress code inferred',human_validated=False)

def evaluate(assessment,inventory,refs,data):
    value=deepcopy(parent.evaluate(assessment,inventory,refs,data));request=assessment['request']
    events=request['occasions'];event=events[-1]['interpretation'] if events else None
    occasion=next((d for d in value['dimensions'] if d['dimension']=='occasion'),None)
    questions=[r for r in assessment['requirements'] if r.get('assessment_purpose')=='inventory_question']
    hard=[r for r in assessment['requirements'] if not r['optional'] and r not in questions]
    blocked=bool(request['unresolved']) or any(r['truth'] is not True for r in hard)
    if questions or blocked or not event or not event.get('appearance_policy') or not occasion or occasion['state']!='tension':
        value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY);return value
    if not all(b['state']=='bound' for b in value.get('restriction_bindings',[])):
        value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY);return value
    rule=event['appearance_policy'];allowed=set(rule['allowed_styles'])
    protected={gid for d in value['dimensions'] if d['dimension']=='preservation' for gid in d.get('garment_ids',[])}
    protected.update(gid for b in value.get('restriction_bindings',[]) for gid in b.get('garment_ids',[]))
    # Parent only proposes options when the complete request and restrictions
    # permit it. Preserve every other advice type and do not widen that gate.
    previous=[a for a in value.get('advice',[]) if a.get('kind')=='hypothetical_category_level_style_option']
    if not previous:
        value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY);return value
    scopes=[s for s in request.get('comparison_scopes',[]) if s['kind']=='selected_members']
    scoped={g['id'] for scope in scopes for _,g in parent.references_bound(scope,inventory,refs)}
    choices=[];remaining=[];advice=[]
    for n,g in enumerate(inventory,1):
        if g['role'] not in ('upper','lower','one_piece','outerwear','unknown') or g['id'] in protected or scopes and g['id'] not in scoped:continue
        styles=reference.fact(n,g,'style',refs);category=reference.fact(n,g,'category',refs);role=reference.fact(n,g,'role',refs)
        if not styles or not category or role!=[g['role']] or {s.replace('_',' ') for s in styles}&allowed:continue
        option='shirt' if g['role']=='upper' and rule['target']=='smart casual' else 'trousers' if g['role']=='lower' and rule['target']=='smart casual' else None
        if not option:remaining.append(name(g));continue
        label='a smart-casual shirt, such as a collared shirt' if option=='shirt' else 'smart-casual trousers'
        choices.append(label+' instead of your '+name(g))
        advice.append(dict(kind='hypothetical_category_level_style_option',text='Consider '+label+' instead of your '+name(g)+'.',garment_ids=[g['id']],evidence_refs=[f'item{n}.category',f'item{n}.role',f'item{n}.style'],option_category=option,owned_alternative=False,guarantee=False,policy_sha256=rule['policy_sha256'],basis='Confirmed style outside the shared occasion appearance range'))
    value['advice']=[a for a in value.get('advice',[]) if a.get('kind')!='hypothetical_category_level_style_option']+advice
    if choices:
        value['improvement']='For the suggested smart-casual style, you could consider '+join(choices)+'. These are possible clothing types, not verified items you own. Check any actual dress code.'
        if remaining:value['improvement']+=' The confirmed style of your '+join(remaining)+' also differs from the suggested style.'
    else:
        value['improvement']='Compare the confirmed styles with the suggested style while keeping any items you asked to keep. No alternative clothing has been verified.'
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value

def _build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    result=parent.parent.review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.parent.CompiledReviewClause,requirement_reader=parent.parent.review_conditions)
    assessment=result['review_assessment'];evaluation=assessment['appearance_evaluation']
    questions=[r for r in assessment['requirements'] if r.get('assessment_purpose')=='inventory_question']
    for row in questions:row['text']=parent.parent.inventory_answer(row,result['assessment']['inventory'],assessment['evidence_references'])
    ids={r['identity_sha256'] for r in questions}
    assessment['suggestions']=[s for s in assessment['suggestions'] if not(s.get('kind')=='requirement_check' and set(s.get('requirements',[]))<=ids)]
    result['presentation']['explanation']=' '.join(d['text'] for d in evaluation['dimensions'] if d.get('display') is not False)
    return result

def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,baseline,data,image_sha,request_reader=request_reader))
