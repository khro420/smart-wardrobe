"""Prioritized inventory answers and bounded conditional occasion advice."""
from . import review_feedback_v149 as parent, review_request_v1210 as language
from . import review_feedback, review_reference as reference, review_conditions
from .request_assessment_candidate import CompiledReviewClause
from .review_feedback_v141 import name,join
VERSION='active-review-request-feedback-1.4.10'
POLICY_VERSION='review-shared-occasion-appearance-1.0.1'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,
            basis='Inventory presence is not an obligation; conditional category-level advice uses confirmed shared-policy contrasts')


def inventory_answer(row,inventory,refs):
    query=row['source']['text'].rstrip('.?')
    text=('Yes. The confirmed outfit includes '+query+'.' if row['truth'] is True else
          'No confirmed '+query.removeprefix('a ').removeprefix('an ')+' is present.' if row['truth'] is False else
          'I cannot confirm '+query+' from the recorded clothing types and attributes.')
    requested={v for p in row['predicates'] if p['attribute']=='category' for v in p['values']}
    colours={v for p in row['predicates'] if p['attribute']=='palette_colour' for v in p['values']}
    if 'shirt' in requested and row['truth'] is not True:
        for n,g in enumerate(inventory,1):
            category=reference.fact(n,g,'category',refs);palette=reference.fact(n,g,'colours',refs)
            if category not in (['top'],['t_shirt']) or not palette or colours and not colours&set(palette): continue
            if category==['top']:
                text+=' A '+join(palette)+' top is confirmed, but the generic Top category does not establish Shirt or T-shirt.'
            else:
                text+=' The confirmed upper is a '+join(palette)+' T-shirt, which is a different category from Shirt.'
            break
    return text


def evaluate(assessment,inventory,refs,data):
    value=parent.evaluate(assessment,inventory,refs,data)
    questions=[r for r in assessment['requirements'] if r.get('assessment_purpose')=='inventory_question']
    hard=[r for r in assessment['requirements'] if not r['optional'] and r not in questions]
    blocked=bool(assessment['request']['unresolved']) or any(r['truth'] is not True for r in hard)
    question_ids={r['identity_sha256'] for r in questions}
    for dimension in value['dimensions']:
        row=next((r for r in questions if dimension.get('requirement_identity')==r['identity_sha256']),None)
        if row:
            dimension.update(dimension='inventory',text=inventory_answer(row,inventory,refs),
                             state='positive' if row['truth'] is True else 'absent' if row['truth'] is False else 'unresolved')
    # An inventory answer already used as the verdict need not be repeated as a
    # separate clarification. Keep the structured dimension and all source refs.
    value['clarifications']=[c for c in value.get('clarifications',[]) if c.get('requirement_identity') not in question_ids]
    if questions and not blocked:
        value['overall']=' '.join(inventory_answer(r,inventory,refs) for r in questions)
        value['improvement']=('Confirm the exact clothing type or missing attribute if you can; otherwise keep it Unknown.'
                              if any(r['truth'] is None for r in questions) else
                              'The inventory question does not require changing clothes.')
        value['advice']=[a for a in value.get('advice',[]) if not set(a.get('requirements',[]))&question_ids]
        if not assessment['request']['occasions']:
            value['dimensions']=[d for d in value['dimensions'] if d['dimension'] in ('inventory','requirements')]
    # A conditional suggestion may explain a confirmed contrast; it is not an
    # available wardrobe alternative or a new dress-code rule.
    events=assessment['request']['occasions'];event=events[-1]['interpretation'] if events else None
    occasion=next((d for d in value['dimensions'] if d['dimension']=='occasion'),None)
    keep_resolved=all(b['state']=='bound' for b in value.get('restriction_bindings',[]))
    if not questions and not blocked and keep_resolved and event and event.get('appearance_policy') and occasion and occasion['state']=='tension':
        rule=event['appearance_policy'];allowed=set(rule['allowed_styles'])
        protected={gid for d in value['dimensions'] if d['dimension']=='preservation' for gid in d.get('garment_ids',[])}
        for n,g in enumerate(inventory,1):
            styles=reference.fact(n,g,'style',refs);category=reference.fact(n,g,'category',refs)
            if g['id'] in protected or not styles or not category or {s.replace('_',' ') for s in styles}&allowed:continue
            option='shirt' if g['role']=='upper' and rule['target']=='smart casual' else 'trousers' if g['role']=='lower' and rule['target']=='smart casual' else None
            if option is None:continue
            label=('a smart-casual shirt, such as a collared shirt' if option=='shirt' else 'smart-casual trousers')
            text='If you want the recorded smart-casual appearance, consider '+label+' instead of your '+name(g)+', which has confirmed '+join(s.replace('_','-') for s in styles)+' styling. This is a suggested type, not a verified item you own. Check any actual dress code.'
            suggestion=dict(kind='hypothetical_category_level_style_option',text=text,garment_ids=[g['id']],
                            evidence_refs=[f'item{n}.category',f'item{n}.role',f'item{n}.style'],
                            option_category=option,owned_alternative=False,guarantee=False,
                            policy_sha256=rule['policy_sha256'],basis='Confirmed style outside the shared occasion appearance range')
            value.setdefault('advice',[]).append(suggestion);value['improvement']=text
            break
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value


def _build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    result=review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,
        assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=CompiledReviewClause,requirement_reader=review_conditions)
    assessment=result['review_assessment'];evaluation=assessment['appearance_evaluation']
    questions=[r for r in assessment['requirements'] if r.get('assessment_purpose')=='inventory_question']
    for row in questions:row['text']=inventory_answer(row,assessment['inventory'] if 'inventory' in assessment else result['assessment']['inventory'],assessment['evidence_references'])
    ids={r['identity_sha256'] for r in questions}
    assessment['suggestions']=[s for s in assessment['suggestions'] if not(s.get('kind')=='requirement_check' and set(s.get('requirements',[]))<=ids)]
    result['presentation']['explanation']=' '.join(d['text'] for d in evaluation['dimensions'] if d.get('display') is not False)
    return result


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,baseline,data,image_sha,request_reader=request_reader))
