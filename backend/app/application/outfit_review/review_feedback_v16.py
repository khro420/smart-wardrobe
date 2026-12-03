"""Reviewer-only assessment of source-bound objectives on confirmed evidence."""
from . import review_feedback_v152 as baseline, review_request_v14 as language
from . import requirement_coverage, review_reference

VERSION = 'active-review-request-feedback-1.6.0'


def compare(row, inventory, refs):
    axis, target = row['axis'], row['value']
    field = 'colours' if axis == 'palette_goal' else 'style'
    aliases = [f'item{i}' for i in range(1, len(inventory)+1)]
    facts = {}
    for i, garment in enumerate(inventory, 1):
        for key in (field, 'role'):
            fact = review_reference.fact(i, garment, key, refs)
            if fact:
                facts[f'item{i}.{key}'] = fact
    state = 'unresolved'
    text = 'Confirm the garment details to assess this goal.'
    if axis in ('dress_code', 'appearance'):
        entry = dict(scope_uncertain=any(a+'.role' not in facts for a in aliases),
                     quantifier='all_present', applicable_items=aliases,
                     predicates=[dict(attribute='style', operator='contains_any', values=[target])])
        truth, _ = requirement_coverage.comparison(entry, facts)
        state = {True:'alignment', False:'tension', None:'unresolved'}[truth]
        label = target.replace('_', ' ')
        subject = 'stated dress code' if axis == 'dress_code' else 'desired look'
        text = {True:f'The confirmed styles match your {label} {subject}.',
                False:f'Some confirmed garment styles differ from your {label} {subject}.',
                None:f'There is insufficient confirmed style information to assess your {label} {subject}.'}[truth]
    else:
        sets = [set(facts.get(a+'.'+field, ())) for a in aliases]
        if len(sets)>=2 and all(sets) and not any('multicoloured' in s for s in sets):
            shared = set.intersection(*sets)
            different = any(s != sets[0] for s in sets)
            state = 'recorded_relationship'
            if axis == 'palette_goal':
                text = ('The recorded colours differ across these pieces.' if different else 'The pieces repeat the same recorded colours.')
                if target == 'intentional_contrast':
                    text += ' This gives you a colour difference to work with.' if different else ' A colour difference is not evident in the confirmed details.'
                elif shared:
                    text += ' They share '+', '.join(sorted(shared))+'.'
            elif target == 'intentional_contrast':
                text = 'The saved styles differ, consistent with your intention to mix styles.' if different else 'The shared style labels do not show the contrast you wanted.'
            else:
                text = 'The pieces share '+', '.join(sorted(shared))+' styling.' if shared else 'The pieces have different saved styles.'
    return dict(dimension=axis, state=state, text=text, source=row['source'],
                evidence_refs=list(facts), garment_ids=[g['id'] for g in inventory])


def _build(record, candidate, baseline_feedback, data, image_sha):
    result = baseline._build(record, candidate, baseline_feedback, data, image_sha, request_reader=language)
    assessment = result['review_assessment']
    request = assessment['request']
    evaluation = assessment['appearance_evaluation']
    presentation = result['presentation']
    result['version'] = assessment['version'] = VERSION
    confirmation = data.get('occasion_review') or {}
    manual = dict(appearance=confirmation.get('intended_style'), dress_code=confirmation.get('dress_code'),
                  style_goal=data.get('style_goal'), palette_goal=data.get('palette_goal'))
    if (data.get('preview_options') or {}).get('intentional_colour_difference'):
        manual['palette_goal'] = 'intentional_contrast'
    conflicts = []
    dress_code_mismatch = False
    appearance_mismatch = False
    rendered = set()
    for row in request['review_objectives']:
        axis = row['axis']
        if row['status'] != 'understood' or axis not in manual or (axis,row['value']) in rendered:
            continue
        rendered.add((axis,row['value']))
        if manual[axis] not in (None, 'not_requested', row['value']):
            conflicts.append('Your '+axis.replace('_',' ')+' setting differs from the request. Which should apply?')
            continue
        dim = compare(row, result['assessment']['inventory'], assessment['evidence_references'])
        evaluation['dimensions'].append(dim)
        presentation['explanation'] += ' '+dim['text']
        if axis == 'appearance' and dim['state'] == 'tension':
            appearance_mismatch = True
        if axis == 'dress_code' and dim['state'] != 'alignment':
            dress_code_mismatch = dim['state'] == 'tension'
            conflicts.append('Check the stated dress code against the confirmed styles before deciding what to change.')
    clarifications = list(dict.fromkeys([r['reason'] for r in request['unresolved']]+conflicts))
    if clarifications:
        if dress_code_mismatch or any(r['truth'] is False and not r['optional']
                                      and r.get('assessment_purpose') != 'inventory_question'
                                      for r in assessment['requirements']):
            summary = 'The confirmed details conflict with a stated requirement.'
        else:
            summary = 'Some parts of your request need clarification.'
        evaluation['overall'] = presentation['summary'] = summary
        if not presentation['explanation'].strip():
            presentation['explanation'] = ' '.join(clarifications)
        evaluation['improvement'] = presentation['improvement'] = ' '.join(clarifications)
        evaluation['advice'] = []
    elif appearance_mismatch and not any(r['truth'] is False and not r['optional']
                                         for r in assessment['requirements']):
        evaluation['overall'] = presentation['summary'] = 'Some confirmed styles differ from the look you want.'
        evaluation['improvement'] = presentation['improvement'] = (
            'Review the confirmed styles against your desired look. '
            'No alternative garments have been verified.')
    return result


def build(record, candidate, baseline_feedback, data, image_sha, **kwargs):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda: _build(record, candidate, baseline_feedback, data, image_sha))
