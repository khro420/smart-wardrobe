"""Additive active-review presentation. Archived E14/E15 assessments stay exact.

One bounded category/activity rule, no new wardrobe eligibility or scoring.
Unknown styles stay unknown. No appearance target or dress code is inferred.
"""
from copy import deepcopy
from .activity_occasion import interpret_for_review

VERSION = 'active-review-partial-appearance-1.0.0'
POLICY = 'jersey-shorts-active-sport-appearance-v1'


def goal_requirements(raw):
    """Reuse existing typed NLP; an uninterpretable goal is never declared covered."""
    from app.development.mixed_wardrobe import semantic_appearance as semantic
    from app.domain.value_objects.attribute_conditions import AttributeRequestError
    try:
        doc = semantic.document(raw, semantic.propose(raw))
    except (ValueError, AttributeRequestError):
        return dict(state='unassessed', requirements=None)
    request = doc['request']
    hard = doc.get('hard_intent') or {}
    conditions = (hard.get('conditions') or {}).get('groups') or []
    requirements = dict(groups=conditions, categories=request.get('garment_categories'),
        formality=request.get('formality'), optional=doc.get('optional'))
    return dict(state='interpreted', revision=doc.get('revision'), requirements=requirements,
        has_conditions=bool(conditions or request.get('garment_categories') or request.get('formality') or doc.get('optional')))


def colour_links(result):
    """Expose the already bound E6 findings even without a colour goal."""
    assessment = result['assessment']
    refs = assessment['fixture_references']
    inventory = assessment['inventory']
    names = {g['id']:g['category'].replace('_', ' ') for g in inventory}
    links = []
    for relationship in assessment['e6']['relationships']:
        if relationship['kind'] != 'colours':
            continue
        ids = relationship['garment_ids']
        colour = relationship['value']
        keys = [key for key, ref in refs.items() if key.endswith('.colours')
            and ref['state'] == 'confirmed' and colour in ref['value'] and ref['garment_ids'][0] in ids]
        if len(keys) != len(ids) or len(ids) < 2:
            continue
        labels = ', '.join(names[id] for id in ids[:-1])+' and '+names[ids[-1]]
        links.append(dict(text=f'{colour.capitalize()} is recorded in the {labels}. Repeated colour alone does not establish colour harmony.',
            garment_ids=ids, evidence_refs=keys, kind='confirmed_colour_repetition'))
    return links


def real_feedback(record, candidate, baseline, data, image_sha):
    from app.development.outfit_review_pilot.occasion_view import real_feedback as original
    result = original(record, candidate, baseline, data, image_sha)
    if result is None:
        return None
    result = deepcopy(result)
    result['version'] = VERSION
    assessment = result['assessment']
    view = result['presentation']
    links = colour_links(result)
    result['partial_appearance'] = extension = dict(version=VERSION, colour_links=links,
        overall_suitability=None, requirements_reassessed=False, rule=None, semantic_occasion=None,
        goal_scope=None, evidence_refs=[], garment_ids=[], state='not_applied', reason=None)
    view['colour_note'] = ' '.join(link['text'] for link in links) or view['colour_note']
    comparison = assessment['appearance_comparison']
    # Existing explicit targets, conflicts and unresolved requirements always
    # take priority. Do not turn this partial policy into an alternative judge.
    if comparison['target_style'] or data['requirements'].strip() or comparison['unresolved_additional_requirements']:
        extension['reason'] = 'Explicit appearance/requirements retain the existing independent comparison'
        return result
    try:
        occasion = interpret_for_review(data['occasion'])
    except ValueError:
        extension.update(state='clarification', reason='Activity or participant role could not be interpreted safely')
        view.update(summary='Clarify your activity or role', explanation='I can describe the confirmed clothes, but cannot reliably interpret this occasion yet.',
            improvement='State one activity and whether you are participating, watching or attending.')
        return result
    extension['semantic_occasion'] = occasion.model_dump(mode='json')
    goal = goal_requirements(data['goal'])
    extension['goal_scope'] = goal
    if occasion.requirements or occasion.dress_code or occasion.formality or goal.get('has_conditions'):
        extension.update(state='requirements_unassessed', reason='Source-bound requirements need their own qualified comparison')
        view.update(summary='Some requirements still need checking', explanation='Your stated conditions are retained, but this category-only appearance check cannot establish whether they are met.',
            improvement='Check the stated requirements before deciding whether to change clothing.')
        return result
    refs = assessment['fixture_references']
    matched = []
    for n, garment in enumerate(assessment['inventory'], 1):
        alias = f'item{n}'
        if (garment['category'], garment['role']) not in (('jersey', 'upper'), ('shorts', 'lower')):
            continue
        keys = [alias+'.category', alias+'.role']
        if all(refs.get(k, {}).get('state') == 'confirmed' and refs[k]['garment_ids'] == [garment['id']]
               and refs[k]['value'] == [garment[k.rsplit('.', 1)[1]]] for k in keys):
            matched.append((garment, keys))
    eligible = (getattr(occasion, 'activity_class', None) == 'athletic_activity'
        and occasion.role in ('participant', 'player')
        and {g['category'] for g, _ in matched} == {'jersey', 'shorts'})
    if not eligible:
        extension.update(state='not_supported', reason='No approved category/activity appearance rule applies')
        view.update(summary='A styling verdict is not established', explanation='The confirmed clothes are recorded, but categories alone do not establish their appearance match for this activity.',
            improvement='If a particular look or dress code matters, state it. Otherwise no clothing change is established by this check.')
        return result
    extension.update(state='partial', rule=POLICY, reason='Confirmed jersey and shorts with a source-grounded active sport role',
        garment_ids=[g['id'] for g, _ in matched], evidence_refs=[key for _, keys in matched for key in keys])
    view.update(summary='A sporty appearance, with limits',
        explanation='Your confirmed jersey and shorts support a sporty appearance relevant to active sport. This is a limited appearance observation, not an overall verdict on your outfit or event.',
        improvement='No clothing change is established by this category-only check. If the event has clothing requirements, confirm those before deciding.')
    view['uncertainties'] = [
        'No dress code, venue acceptance, physical suitability, protection, comfort or performance has been verified.',
        'This category-based observation does not assign saved style labels or assess every garment.',
        *(['Your full goal remains recorded, but its meaning has not been fully assessed.'] if goal['state']=='unassessed' else []),
    ]
    return result
