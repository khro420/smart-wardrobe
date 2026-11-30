"""Additive generation/presentation correction; the1.3 semantic reader is intact.

No score or raw judgment is repaired. Old-reader acceptance precedes every
presentation operation. Existing1.2 and1.3.0 readers retain their exact outputs.
"""
from copy import deepcopy
import json
from . import assessment_v13 as previous

VERSION = previous.VERSION
GENERATION_CONTRACT = 'outfit-review-relationship-generation-1.2.0'
FEEDBACK_VERSION = 'outfit-review-feedback-1.3.1'
PRESENTATION = 'outfit-review-relationship-presentation-1.1.0'
prepare = previous.prepare

ANCHORS = {
    'strong': '90: a clear, defining positive relationship, not just complete facts or matching labels. No selected concern.',
    'coherent': '75: a supported but moderate positive relationship. Not a default for every assessable dimension.',
    'mixed': '50: a specific strength and distinct substantive concern, both supported. Not a compromise number or a demand to find flaws.',
    'needs_attention': '25: a supported appearance concern. Not a penalty for uncertainty, difference or unconventional styling.',
    'not_assessable': 'No number: insufficient evidence or no defensible aesthetic judgment. Neutral facts do not require an evaluation.',
}


def request_payload(confirmation, occasion):
    payload = previous.request_payload(confirmation, occasion)
    payload.update(generation_contract=GENERATION_CONTRACT, anchors=ANCHORS,
        reasoning_order=['Identify confirmed interacting facts and a valid mechanism.',
                         'Judge its effect relative to the typed purpose, role and explicit requirements or optional wish.',
                         'Choose defining/supporting significance, then the corresponding anchor; never target a number.'],
        purpose_boundaries=['Explicit code is a user requirement, not verified organizer evidence.',
                            'Activity/role describes the purpose, not an unstated dress rule.',
                            'Additional wishes remain user wishes, not confirmed garment properties or certified fulfillment.',
                            'Physical suitability, fit, performance and composition stay unverified.'])
    if len(json.dumps(payload, ensure_ascii=False).encode()) > 14000:
        raise ValueError('Reasoning input exceeds the existing context budget')
    return payload


def _partial_plans(template, c, name, occasion):
    plans = [{'const': []}]
    for refs in [c['required'][name], *previous._generation_scopes(c, name)]:
        attributes = [ref for ref in refs if ref.startswith('item') and not ref.endswith('.role')]
        layers = [ref for ref in refs if ref.startswith('layer')]
        if not attributes and not layers: continue
        for effect in template['properties']['effect']['enum']:
            branch = deepcopy(template)
            branch['properties']['effect'] = {'enum': [effect]}
            bound = previous._bind_scope(branch, refs, c, name, occasion)
            if bound is None: continue
            mechanisms = bound['properties']['mechanism']['enum']
            # Old validation requires actual attribute values, not merely roles.
            # A single known value is not repetition or a comparative balance.
            if len(attributes) < 2:
                mechanisms = [m for m in mechanisms if m not in ('repetition', 'contrast', 'balance')]
            if not any(ref.endswith('.style') for ref in attributes):
                mechanisms = [m for m in mechanisms if m != 'purpose']
            if not layers: mechanisms = [m for m in mechanisms if m != 'layer_order']
            if not mechanisms: continue
            bound['properties']['mechanism'] = {'enum': mechanisms}
            plans.append({'type': 'array', 'prefixItems': [bound], 'minItems': 1, 'maxItems': 1})
    return plans


def decoding_schema(confirmation, occasion):
    schema = previous.decoding_schema(confirmation, occasion)
    c = prepare(confirmation, occasion)[3]
    for name, slot in zip(previous.base.DIMENSIONS, schema['properties']['dimensions']['prefixItems']):
        for branch in slot['anyOf']:
            anchor = branch['properties']['anchor']['const']
            relationships = branch['properties']['relationships']
            if anchor == 'not_assessable':
                template = relationships.get('items')
                branch['properties']['relationships'] = ({'anyOf': _partial_plans(template, c, name, occasion)}
                                                          if template else {'const': []})
            elif anchor == 'strong':
                for plan in relationships['anyOf']:
                    # The anchor is still freely selected. If selected, its
                    # primary whole-outfit strength must actually be defining.
                    plan['prefixItems'][0]['properties']['significance'] = {'const': 'defining'}
    return schema


SYSTEM_PROMPT = previous.SYSTEM_PROMPT + """
Additional generation1.2 guidance:
First ground the relationship, then choose its significance and anchor. Complete
facts do not imply75 or90.90 requires a defining aesthetic strength;75 is a
moderate supported strength.50 needs independently grounded benefits and concerns.
25 needs a genuine supported tension. Do not vary anchors just for variety.
Unknown composition/performance does not by itself invalidate an appearance-only
colour/style/pattern judgment; use the per-dimension eligibility. You may still
abstain when your aesthetic judgment is insufficient. An explicit appearance code
can be compared with reviewed styles without claiming physical or venue compliance.
For partial insights, cite the attributes that support the mechanism: roles are
not styles; one value is not repetition. Empty partial insight is valid.
Consider the actual purpose/role and stated styling wish, not a generic label or
an unstated preference for uniformity. Deliberate mixed styles can be coherent.
A secondary subset should add a different mechanism or meaningful distinction,
not restate the primary judgment. Advice is optional and should add a useful action.
No free-form garment facts, social rules, materials, fit or performance claims.
"""


def _values(r, c):
    return frozenset((ref.split('.')[-1], tuple(c['facts'][ref])) for ref in r['basis'] if not ref.endswith('.role'))


def _display_groups(relationships, c):
    groups = []
    for index, r in enumerate(relationships):
        signature = tuple(r[k] for k in ('effect', 'mechanism', 'goal', 'significance'))
        found = None
        for group in groups:
            existing = relationships[group[0]]
            same = signature == tuple(existing[k] for k in ('effect', 'mechanism', 'goal', 'significance'))
            if same and _values(r,c) == _values(existing,c) and (set(r['basis']) <= set(existing['basis']) or set(existing['basis']) <= set(r['basis'])):
                found = group;break
        if found is None: groups.append([index])
        elif len(r['basis']) > len(relationships[found[0]]['basis']): found.insert(0,index)
        else: found.append(index)
    return groups


def _purpose(occasion):
    return previous.legacy.context_label(occasion)


def _names(r, c):
    keys = {ref.split('.')[0] for ref in r['basis'] if ref.startswith('item')}
    for ref in r['basis']:
        if ref.startswith('layer'): keys.update(c['layers'][ref])
    return ', '.join(i['label'] for i in c['inventory'] if i['alias'] in keys)


def _explain(r, name, c, occasion):
    names = _names(r,c)
    attributes = [ref for ref in r['basis'] if ref.startswith('item') and not ref.endswith('.role')]
    field = 'style' if name in ('style_consistency','occasion_suitability') else 'colours' if name == 'colour_coordination' else 'pattern'
    selected = [ref for ref in attributes if ref.endswith('.'+field)]
    values = sorted({v.replace('_',' ') for ref in selected for v in c['facts'][ref]})
    if name == 'occasion_suitability':
        source = f'The reviewed {" / ".join(values)} appearance of your {names}'
        explicit = occasion.dress_code or occasion.formality
        target = f'your explicit {explicit.replace("_", " ")} appearance request for {_purpose(occasion)}' if explicit else _purpose(occasion)
        if r['effect'] == 'purpose_tension':
            text = f'{source} is judged to be in tension with {target}. The concern is that appearance comparison, not a newly assumed event rule.'
        else:
            text = f'{source} is judged to form a coherent direction for {target}. The pieces are evaluated together against that purpose, rather than rated individually for their labels.'
        return text + (' This is not verification of venue compliance.' if explicit else ' No unstated dress code is assumed.') + (' Physical performance and safety remain unassessed.' if getattr(occasion,'appearance_only',False) else '')
    if r['mechanism'] == 'repetition':
        common = sorted(set.intersection(*(set(c['facts'][ref]) for ref in attributes)))
        source = f'Repeating {" / ".join(common).replace("_", " ")} links your {names}'
    elif r['mechanism'] == 'layer_order':
        labels = {i['alias']:i['label'] for i in c['inventory']}
        pairs = [f'{labels[a]} over {labels[b]}' for ref in r['basis'] if ref.startswith('layer') for a,b in [c['layers'][ref]]]
        source = 'The confirmed arrangement ('+'; '.join(pairs)+') establishes an outer/inner structure'
    elif name == 'pattern_layering':
        patterns = []
        labels = {i['alias']:i['label'] for i in c['inventory']}
        for ref in selected:patterns.append('/'.join(c['facts'][ref])+' on '+labels[ref.split('.')[0]])
        source = 'The confirmed patterns are '+'; '.join(patterns)
    else:
        source = (f'Your {names} bring together '+', '.join(values)+' appearance directions' if name == 'style_consistency'
                  else f'Your {names} form the recorded palette for this judgment')
    meaning = {'cohesion':'a coherent connection',
               'intentional_contrast':'intentional contrast, rather than a mismatch',
               'competition':'possible competition for visual attention',
               'purpose_tension':'an appearance tension'}[r['effect']]
    goal = {'visual_continuity':'a visually connected outfit', 'deliberate_contrast':'an intentionally contrasting look',
            'focal_balance':'a clearer visual focus'}[r['goal']]
    return f'{source}. The AI reads this as {meaning} for {goal}.' + (' That concern applies if this styling direction is your aim, not because difference itself is a flaw.' if r['effect']=='competition' else '')


def assess(confirmation, occasion, raw, run):
    verified = previous.assess(confirmation, occasion, raw, run) # Unchanged independent gate FIRST.
    result = deepcopy(verified)
    c = verified['reasoning_catalog']
    highlights = [];concerns = [];grouping = {}
    for d, section in zip(result['rubric']['dimensions'],result['sections']):
        groups = _display_groups(d['relationships'],c);grouping[d['name']]=groups
        explanations = []
        for group in groups:
            r = d['relationships'][group[0]]
            text = _explain(r,d['name'],c,occasion);explanations.append(text)
            title = d['name'].replace('_',' ').capitalize()
            brief = f'{title}: your {_names(r,c)} '+({'cohesion':'are read as a coherent combination.',
                'intentional_contrast':'are read as deliberate contrast.',
                'competition':'have a selected visual-focus tradeoff.',
                'purpose_tension':'have a reviewed appearance tension with the stated purpose or requirement.'}[r['effect']])
            (highlights if r['effect'] in previous.POSITIVE else concerns).append(brief)
        if not explanations:
            explanations = ['No complete judgment: '+' '.join(d['missing_evidence'] or ['The AI did not establish a defensible relationship.'])]
        elif d['score'] is None:explanations.insert(0,'Limited insight only; this dimension has no complete rating.')
        d['explanation']=' '.join(explanations);section['text']=d['explanation']
    result.update(version=FEEDBACK_VERSION,presentation_version=PRESENTATION,display_relationship_groups=grouping,
                  strengths=list(dict.fromkeys(highlights)),potential_improvements=list(dict.fromkeys(concerns)))
    result['overall_assessment']=f'Appearance assessment for {_purpose(occasion)}. '+('Grounded appearance tensions were selected alongside supported insights.' if concerns else 'No grounded appearance conflict was selected.')+' '+('All four experimental dimensions are assessed.' if result['rubric']['score'] is not None else 'Missing or unassessed dimensions prevent an overall score.')
    # All original relationships, raw judgments, evidence, numbers and flags stay
    # present. Grouping affects presentation only after independent acceptance.
    return result
