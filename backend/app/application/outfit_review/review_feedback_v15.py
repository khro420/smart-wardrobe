"""Shared soft activity defaults and precise, non-rebinding clarification."""
from copy import deepcopy
from . import review_feedback_v1410 as parent,review_request_v13 as language
from . import review_reference as reference,review_reference_v2 as diagnosis
from app.application.recommendation import occasion_garment_preferences as categories

VERSION='active-review-request-feedback-1.5.0'
POLICY_VERSION='review-activity-category-appearance-1.0.0'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,category_policy_sha256=categories.HASH,
            human_validated=False,basis='Shared soft category defaults; exact confirmed-member diagnostic only, no silent rebinding')


def evaluate(assessment,inventory,refs,data):
    value=deepcopy(parent.evaluate(assessment,inventory,refs,data));request=assessment['request'];issues=[]
    for scope in request.get('comparison_scopes',[]):
        if scope['kind']!='selected_members':continue
        _,error,detail=diagnosis.diagnose(scope['selectors'],inventory,refs)
        if error:issues.append(dict(text=error,source=scope['source'],reference_diagnostic=detail))
    for restriction in request.get('restrictions',[]):
        if restriction['state']=='unresolved':continue
        _,error,detail=diagnosis.diagnose(restriction['selectors'],inventory,refs,restriction.get('reference_attributes',[]))
        if error:issues.append(dict(text=error,source=restriction['source'],reference_diagnostic=detail))
    for issue in issues:
        for row in (*value['dimensions'],*value.get('clarifications',[]),*value.get('restriction_bindings',[])):
            if row.get('source')==issue['source'] and (row.get('state')=='unresolved' or 'text' in row):
                row.update(text=issue['text'],reference_diagnostic=issue['reference_diagnostic'])
        if not any(c.get('source')==issue['source'] for c in value['clarifications']):value['clarifications'].append(issue)
    hard=[r for r in assessment['requirements'] if not r['optional'] and r.get('assessment_purpose')!='inventory_question']
    blocked=bool(request['unresolved']) or any(r['truth'] is not True for r in hard)
    if issues:
        value['advice']=[]
        if not blocked:
            value['overall']='A partial review; the requested garment needs clarification.'
            value['improvement']=' '.join(dict.fromkeys(i['text'] for i in issues))
        for row in value['dimensions']:
            if row['dimension']=='occasion':row['text']='For the whole confirmed outfit only: '+row['text']+' This does not assess the unresolved garment reference.'
    events=request['occasions'];activity=events[-1].get('activity_context') if events else None
    groups=[r for r in assessment['requirements'] if r.get('assessment_purpose')!='inventory_question']
    disabled=categories.suppressed(groups,any(r['optional'] for r in groups))
    rules=categories.defaults(activity,disabled) if not issues else {}
    scopes=[s for s in request.get('comparison_scopes',[]) if s['kind']=='selected_members']
    scoped_ids={g['id'] for s in scopes for n,g in references_bound(s,inventory,refs)}
    protected={gid for b in value.get('restriction_bindings',[]) for gid in b.get('garment_ids',[])}
    for n,g in enumerate(inventory,1):
        if g['role'] not in rules or scopes and g['id'] not in scoped_ids:continue
        category=reference.fact(n,g,'category',refs);styles=reference.fact(n,g,'style',refs)
        sleeve=reference.fact(n,g,'sleeve_length',refs)
        matched=categories.match(category[0] if category and category!=['unknown'] else None,sleeve,rules[g['role']])
        relevant=[f'item{n}.{f}' for f in ('category','role','style','sleeve_length') if reference.fact(n,g,f,refs)]
        if not category or category==['unknown'] or not styles or reference.fact(n,g,'role',refs)!=[g['role']]:
            text='The activity category preference cannot be fully assessed for this piece because its clothing type or style is not confirmed.';state='unresolved'
        elif not 'sporty' in styles:
            # The existing occasion dimension explains the style contrast.
            continue
        elif matched:
            text=('The confirmed shorts match' if g['role']=='lower' else 'The confirmed upper matches')+' the optional category preference for recreational '+activity['subtype']+'. This is appearance guidance, not physical suitability.';state='positive'
        else:
            text=('Shorts are a preferred option for recreational '+activity['subtype']+'; trousers remain an allowed alternative.' if g['role']=='lower' else 'A short-sleeve top is a preferred option for this activity; other eligible sporty uppers remain allowed.');state='optional_contrast'
        value['dimensions'].append(dict(dimension='category_preference',state=state,text=text,garment_ids=[g['id']],evidence_refs=relevant,rule=categories.VERSION,policy_sha256=categories.HASH,mandatory=False))
        if state=='optional_contrast' and g['role']=='lower' and g['category']=='trousers' and not blocked and not issues and g['id'] not in protected and not any(r.get('assessment_purpose')=='inventory_question' for r in assessment['requirements']):
            text='If you want the recreational '+activity['subtype']+' category default, you could consider sporty shorts instead of trousers. Trousers remain allowed. This is a hypothetical clothing type, not a verified item you own; physical suitability has not been verified.'
            value.setdefault('advice',[]).append(dict(kind='optional_activity_category',text=text,garment_ids=[g['id']],evidence_refs=relevant,policy_sha256=categories.HASH,owned_alternative=False,guarantee=False,mandatory=False));value['improvement']=text
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def references_bound(scope,inventory,refs):
    rows,error=reference.bind(scope['selectors'],inventory,refs)
    return [] if error else rows


def _build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    result=parent.review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=parent.CompiledReviewClause,requirement_reader=parent.review_conditions)
    assessment=result['review_assessment'];evaluation=assessment['appearance_evaluation']
    questions=[r for r in assessment['requirements'] if r.get('assessment_purpose')=='inventory_question']
    for row in questions:row['text']=parent.inventory_answer(row,result['assessment']['inventory'],assessment['evidence_references'])
    ids={r['identity_sha256'] for r in questions}
    assessment['suggestions']=[s for s in assessment['suggestions'] if not(s.get('kind')=='requirement_check' and set(s.get('requirements',[]))<=ids)]
    result['presentation']['explanation']=' '.join(d['text'] for d in evaluation['dimensions'] if d.get('display') is not False)
    return result


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,baseline,data,image_sha,request_reader=request_reader))
