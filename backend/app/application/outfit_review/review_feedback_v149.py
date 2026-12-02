"""Consistent appearance conventions, separate confirmed-outfit assessment."""
from . import review_feedback_v148 as parent,review_request_v129 as language,review_feedback,review_reference as reference,review_conditions
from .request_assessment_candidate import CompiledReviewClause
from .review_feedback_v141 import join,name
VERSION='active-review-request-feedback-1.4.9'
POLICY_VERSION='review-shared-occasion-appearance-1.0.0'
POLICY=dict(version=POLICY_VERSION,parent=parent.POLICY_VERSION,human_validated=False,basis='Same pinned appearance conventions as Assistant, confirmed garment facts only; no ranking or fashion scores')

def evaluate(assessment,inventory,refs,data):
    value=parent.evaluate(assessment,inventory,refs,data);request=assessment['request']
    events=request['occasions'];event=events[-1]['interpretation'] if events else None
    if event and event.get('appearance_policy'):
        rule=event['appearance_policy'];allowed=set(rule['allowed_styles']);rows=[(n,g) for n,g in enumerate(inventory,1) if g['role'] in ('upper','lower','one_piece','outerwear','unknown')]
        known=[(n,g,reference.fact(n,g,'style',refs)) for n,g in rows]
        missing=[g['id'] for n,g,styles in known if not styles or not reference.fact(n,g,'category',refs) or not reference.fact(n,g,'role',refs)]
        outside=[g['id'] for n,g,styles in known if styles and not {s.replace('_',' ') for s in styles}&allowed]
        state='context_dependent' if missing or not rows else 'tension' if outside else 'positive'
        target=rule['target'].replace('_','-');label=event['context'].rsplit('.',1)[-1].replace('_',' ')
        text=('The confirmed styles align with the recorded '+target+' appearance convention for this '+label+'.' if state=='positive' else 'Some confirmed styles differ from the recorded '+target+' appearance convention for this '+label+'. This is an appearance contrast, not proof that the outfit is inappropriate.' if state=='tension' else 'The '+label+' is understood, but the style of '+join(name(g) for n,g,s in known if g['id'] in missing)+' is not sufficiently confirmed to assess the complete '+target+' appearance match.')
        if state=='positive' and any(rule['target'] not in {s.replace('_',' ') for s in styles} for n,g,styles in known):
            text='The confirmed styles fall within the recorded '+join(s.replace('_','-') for s in rule['allowed_styles'])+' appearance range. They do not establish an exact '+target+' style match.'
        text+=' No organiser dress code or event compliance has been verified.'
        if rule['assumed_role']:text+=' Ordinary guest attendance is assumed; you did not state a guest role.'
        dimension=next((d for d in value['dimensions'] if d['dimension']=='occasion'),None)
        if dimension is not None:dimension.update(state=state,text=text,display=True,shared_policy=rule,evidence_refs=[f'item{n}.style' for n,g,s in known if s],garment_ids=[g['id'] for n,g,s in known if s])
        blocked=any(r['truth'] is not True for r in assessment['requirements'] if not r['optional'] and r.get('assessment_purpose')!='inventory_question') or request['unresolved']
        if not blocked:
            value['overall']='The recorded appearance aligns with the occasion convention.' if state=='positive' else 'The outfit has an appearance contrast to consider for this occasion.' if state=='tension' else 'A partial occasion review; some clothing details are still unknown.'
            value['clarifications']=[c for c in value['clarifications'] if c.get('kind')!='occasion_suitability']
            value['improvement']='No clothing change is required by the recorded appearance convention. Check any actual organiser instructions separately.' if state=='positive' else 'If you want the '+target+' appearance described here, compare your confirmed styles with that goal before deciding whether to change anything. No replacement garment has been verified.' if state=='tension' else 'Confirm the missing garment styles if you can; keep Unknown when you cannot. Without them, a full appearance judgment is unavailable.'
            if state=='context_dependent':value['clarifications'].append(dict(kind='occasion_suitability',text=value['improvement'],source=events[-1]['source'],garment_ids=missing,evidence_refs=[]))
        value['limitations'].append(rule['limits'] or 'Provisional saved-style convention, not verified event compliance.')
        if event['context']=='activity.sports_exercise':value['limitations'].append('Sporty appearance does not establish comfort, breathability, stretch, moisture-wicking performance, protection, safety or technical sporting suitability.')
    value.update(version=POLICY_VERSION,parent_policy_sha256=value['policy_sha256'],policy_sha256=language.digest(POLICY),source_policy=POLICY)
    return value

def _build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    value=review_feedback.build(record,candidate,baseline,data,image_sha,request_reader=request_reader or language,assessment_version=VERSION,appearance_reader=evaluate,compiled_clause_model=CompiledReviewClause,requirement_reader=review_conditions)
    value['presentation']['explanation']=' '.join(d['text'] for d in value['review_assessment']['appearance_evaluation']['dimensions'] if d.get('display') is not False)
    return value


def build(record,candidate,baseline,data,image_sha,*,request_reader=None):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda:_build(record,candidate,baseline,data,image_sha,request_reader=request_reader))
