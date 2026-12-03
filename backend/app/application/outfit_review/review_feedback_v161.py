"""Objective-aware presentation and conditional options over the existing assessment."""
from copy import deepcopy
from . import review_feedback_v16 as previous, review_reference
from .review_feedback_v141 import name, join

VERSION = 'active-review-request-feedback-1.6.1'


def outcomes(result):
    assessment = result['review_assessment']
    inventory = result['assessment']['inventory']
    refs = assessment['evidence_references']
    rows = []
    for objective in assessment['request']['review_objectives']:
        if objective['status'] != 'understood' or objective['axis'] not in ('appearance', 'dress_code', 'palette_goal', 'style_goal'):
            continue
        row = previous.compare(objective, inventory, refs)
        row.update(target=objective['value'], objective=objective['axis'])
        contrast = objective['value'] == 'intentional_contrast'
        if contrast and row['state'] == 'recorded_relationship':
            field = 'colours' if objective['axis'] == 'palette_goal' else 'style'
            values = [set(review_reference.fact(n, g, field, refs) or ()) for n,g in enumerate(inventory,1)]
            row['state'] = 'alignment' if any(v != values[0] for v in values) else 'tension'
        label = {'appearance':'Desired appearance','dress_code':'Stated dress code',
                 'palette_goal':'Intentional colour contrast' if contrast else 'Colour coordination',
                 'style_goal':'Intentional style contrast' if contrast else 'Style continuity'}[objective['axis']]
        status = {'alignment':'Match', 'tension':'Not achieved', 'unresolved':'Unresolved',
                  'recorded_relationship':'Recorded relationship'}[row['state']]
        row['text'] = label+': '+status+'. '+row['text']
        rows.append(row)
    for row in assessment['appearance_evaluation']['dimensions']:
        if row['dimension'] == 'occasion':
            state = {'positive':'alignment', 'mixed':'tension', 'negative':'tension'}.get(row['state'], row['state'])
            status = {'alignment':'Match', 'tension':'Not achieved'}.get(state, 'Unresolved')
            rows.append(dict(deepcopy(row), objective='occasion', target=None, state=state,
                             text='Occasion suitability: '+status+'. '+row['text']))
    return rows


def options(result, rows):
    assessment = result['review_assessment']
    request = assessment['request']
    hard = [r for r in assessment['requirements'] if not r['optional'] and r.get('assessment_purpose') != 'inventory_question']
    if request['unresolved'] or any(r['truth'] is not True for r in hard):
        return []
    evaluation = assessment['appearance_evaluation']
    bindings = evaluation.get('restriction_bindings', [])
    if any(r['state'] != 'bound' for r in bindings):
        return []
    protected = {gid for r in bindings for gid in r.get('garment_ids', [])}
    inventory = result['assessment']['inventory']
    refs = assessment['evidence_references']
    advice = []
    codes = {r['value'] for r in request['review_objectives']
             if r['axis']=='dress_code' and r['status']=='understood'}
    for row in rows:
        if row['state'] != 'tension':
            continue
        axis, target = row['objective'], row['target']
        if axis == 'occasion':
            events = request['occasions']
            policy = events[-1]['interpretation'].get('appearance_policy') if events else None
            if not policy:
                continue
            target = policy['target'].replace(' ', '_')
        field = 'colours' if axis == 'palette_goal' else 'style'
        if field == 'style' and codes and (axis != 'dress_code' and target not in codes):
            continue
        for n, garment in enumerate(inventory, 1):
            alias = f'item{n}'
            if garment['role'] not in ('upper', 'lower', 'one_piece', 'outerwear') or garment['id'] in protected:
                continue
            # A change to an attribute governed by any mandatory condition can
            # affect same-member conjunctions, alternatives and negation.
            governed = any(alias in r['applicable_items'] and any(
                p['attribute'] in (('palette_colour', 'primary_colour') if field == 'colours' else ('style',))
                for p in r['predicates']) for r in hard)
            if governed:
                continue
            values = review_reference.fact(n, garment, field, refs)
            category = review_reference.fact(n, garment, 'category', refs)
            colours = review_reference.fact(n, garment, 'colours', refs)
            if not values or not category:
                continue
            if field == 'style' and target != 'intentional_contrast' and target in values:
                continue
            label = ((join(colours)+' ') if colours and 'multicoloured' not in colours else '')+name(garment)
            if target == 'intentional_contrast':
                action = ('a different confirmed colour' if field == 'colours' else 'a different saved style')
                text = 'To create the requested '+('colour' if field == 'colours' else 'style')+' difference, you could try the same clothing type with '+action+' in place of your '+label+'.'
            else:
                text = 'For your '+target.replace('_',' ')+' goal, you could consider '+label+' with '+target.replace('_',' ')+' styling.'
            text += ' Keep all other required details. This is a hypothetical option to reassess with the outfit.'
            record = dict(kind='conditional_objective_option', text=text, garment_ids=[garment['id']],
                          evidence_refs=[alias+'.'+f for f in ('category', field)]+([alias+'.colours'] if colours and field!='colours' else []),
                          objective=axis, changed_attribute=field, target=target,
                          owned_alternative=False, guarantee=False,
                          preserved_requirements=[r['identity_sha256'] for r in hard])
            if not any(a['text'] == text for a in advice):
                advice.append(record)
    return advice


def _build(record, candidate, baseline, data, image_sha):
    result = previous._build(record, candidate, baseline, data, image_sha)
    assessment = result['review_assessment']
    evaluation = assessment['appearance_evaluation']
    presentation = result['presentation']
    original_explanation = presentation['explanation']
    rows = outcomes(result)
    assessment['objective_outcomes'] = rows
    result['version'] = assessment['version'] = VERSION
    hard = [r for r in assessment['requirements'] if not r['optional'] and r.get('assessment_purpose') != 'inventory_question']
    unmet = [r for r in rows if r['state'] == 'tension']
    unknown = [r for r in rows if r['state'] in ('unresolved', 'partial')]
    matched = [r for r in rows if r['state'] == 'alignment']
    if any(r['truth'] is False for r in hard):
        summary = 'A mandatory clothing requirement is not met.'
    elif assessment['request']['unresolved'] or any(r['truth'] is None for r in hard):
        summary = 'Some request details need clarification.'
    elif unmet:
        summary = 'Some requested goals are not achieved.'
        if matched:
            summary += ' Other assessed goals match.'
    elif unknown:
        summary = 'Some requested goals remain unresolved.'
    else:
        summary = presentation['summary']
    if unmet and (assessment['request']['unresolved'] or any(r['truth'] is not True for r in hard)):
        summary += ' Some requested goals are also not achieved.'
    evaluation['overall'] = presentation['summary'] = summary
    evaluation['objective_outcomes'] = rows
    objectives = {r['objective'] for r in rows}
    excluded = objectives | ({'colour'} if 'palette_goal' in objectives else set()) | ({'style'} if 'style_goal' in objectives else set()) | {'occasion'}
    general = [d['text'] for d in evaluation['dimensions'] if d['dimension'] not in excluded and d.get('display') is not False]
    presentation['explanation'] = ' '.join([*(r['text'] for r in rows), *general])
    if not presentation['explanation']:
        presentation['explanation'] = original_explanation
    evaluation['dimensions'] = [deepcopy(r) for r in rows]+[
        d for d in evaluation['dimensions'] if d['dimension'] not in excluded]
    advice = options(result, rows)
    evaluation['advice'] = advice
    if advice:
        presentation['improvement'] = ' '.join(a['text'] for a in advice)
        if any(a['target']=='intentional_contrast' for a in advice):
            presentation['improvement'] += ' Choose one contrasting piece first, keeping the other piece as your reference, then reassess the combination.'
    elif unmet and not assessment['request']['unresolved'] and all(r['truth'] is True for r in hard):
        presentation['improvement'] = 'The requested change overlaps a protected or required detail. Keep those requirements and clarify which other part may change.'
    if unknown and not advice and not unmet and not assessment['request']['unresolved']:
        presentation['improvement'] = 'Confirm the missing garment colours or styles needed for your requested comparison. Keep anything you cannot verify Unknown.'
    evaluation['improvement'] = presentation['improvement']
    return result


def build(record, candidate, baseline, data, image_sha, **kwargs):
    from app.application.nlp.cpu_resource_guard import guarded_cpu
    return guarded_cpu(lambda: _build(record, candidate, baseline, data, image_sha))
