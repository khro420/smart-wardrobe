"""Reasoned, source-bound aesthetic judgments; not a visual classifier.

Qwen chooses relationships, tradeoffs, anchors and advice. A catalog makes the
concrete clothing claims independently reproducible from the confirmed review.
No model-generated factual prose is accepted unchecked. Original v1.1 stays intact.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from typing import Literal
from pydantic import Field
from . import assessment as previous
from .contract import Frozen, Digest, Short
from .confirmation_v11 import parse_confirmation, current, provenance
from .observation_v11 import STYLES

VERSION = 'outfit-review-judgments-1.2.0'
ANCHOR_TEXT = {
    'strong': '90: clear, well-supported coherence; no grounded concern was selected.',
    'coherent': '75: a supported, generally coordinated relationship; no grounded conflict was selected.',
    'mixed': '50: both a specific strength and a distinct, supported tradeoff were identified.',
    'needs_attention': '25: a specific supported conflict needs attention.',
    'not_assessable': 'No number: evidence or the aesthetic judgment is insufficient.',
}
NEUTRALS = frozenset(('black', 'white', 'grey'))


class Judgment(Frozen):
    dimension: Literal['occasion_suitability', 'colour_coordination', 'style_consistency', 'pattern_layering']
    anchor: Literal['strong', 'coherent', 'mixed', 'needs_attention', 'not_assessable']
    positive_ids: tuple[Short, ...] = Field(max_length=2)
    concern_ids: tuple[Short, ...] = Field(max_length=2)
    evidence_refs: tuple[Short, ...] = Field(max_length=192)


class Judgments(Frozen):
    version: Literal['outfit-review-judgments-1.2.0']
    catalog_sha256: Digest
    dimensions: tuple[Judgment, ...] = Field(min_length=4, max_length=4)
    advice_ids: tuple[Short, ...] = Field(max_length=3)


def label(item):
    colours = ' and '.join(item.colours.values) if item.colours.state == 'observed' else ''
    kind = item.category.replace('_', ' ')
    if kind == 'unknown':
        role = {'upper': 'upper garment', 'lower': 'lower garment', 'outerwear': 'outer layer',
                'one_piece': 'one-piece garment', 'footwear': 'footwear', 'hosiery': 'hosiery'}.get(item.role, 'garment')
        kind = role + ' (type unconfirmed)'
    return (colours + ' ' + kind).strip()


def context_label(occasion):
    if getattr(occasion, 'appearance_only', False):
        # The pretrained coarse class is fallible metadata, not an occasion
        # policy. Ground styling in the actual source activity instead.
        return occasion.activity.text + (f' as {occasion.role}' if occasion.role != 'unspecified' else '')
    context = occasion.context.replace('.', ' / ').replace('_', ' ')
    return context + (f' as {occasion.role.replace("_", " ")}' if occasion.role != 'unspecified' else '')


def prepare(confirmation, occasion):
    proof = parse_confirmation(confirmation.model_dump_json())
    p, facts, aliases = previous.catalog(proof)
    items = dict(zip(aliases, p.items))
    names = lambda keys: ', '.join(label(items[k]) for k in keys)
    context = context_label(occasion)
    claims, advice = [], []

    def refs(keys, fields=()):
        # Item labels themselves contain only these cited, confirmed facts.
        return sorted({f'{key}.{field}' for key in keys for field in ('category', 'role', 'colours', *fields)
                       if f'{key}.{field}' in facts})

    def claim(dimension, side, kind, keys, text, fields=(), extra=(), opposite=None):
        value = {'id': f'c{len(claims)+1}', 'dimension': dimension, 'side': side, 'kind': kind,
                 'item_refs': list(keys), 'evidence_refs': sorted(set(refs(keys, fields)) | set(extra)),
                 'text': text, 'opposite_group': opposite}
        claims.append(value)
        return value['id']

    def tip(keys, text, fields=(), extra=()):
        advice.append({'id': f'a{len(advice)+1}', 'item_refs': list(keys),
                       'evidence_refs': sorted(set(refs(keys, fields)) | set(extra)), 'text': text})

    # These are factual relationship opportunities, not automatically selected
    # judgments or scores. Qwen decides which are relevant to the full outfit.
    colour_groups = {}
    for key, item in items.items():
        if item.colours.state == 'observed':
            for colour in item.colours.values:
                if colour != 'multicoloured': colour_groups.setdefault(colour, []).append(key)
    for colour, keys in sorted(colour_groups.items()):
        if len(keys) >= 2:
            claim('colour_coordination', 'positive', 'colour_repeat', keys,
                  f'{colour.capitalize()} repeats across your {names(keys)}, creating a visible link between those pieces.')
    neutral = [k for k, i in items.items() if i.colours.state == 'observed' and i.colours.values and set(i.colours.values) <= NEUTRALS]
    for colour, group in sorted(colour_groups.items()):
        accents = [k for k in group if k not in neutral]
        if neutral and len(accents) >= 2 and colour not in NEUTRALS:
            keys = neutral + accents
            claim('colour_coordination', 'positive', 'neutral_accent', keys,
                  f'Your {names(neutral)} {"provides" if len(neutral)==1 else "provide"} a neutral base, while {colour} repeats across your {names(accents)}, tying the accent pieces together.')
            tip(keys, f'You can keep the {colour} repetition between your {names(accents)} and use your {names(neutral)} as the base; an extra colour is not necessary to make this relationship work.')
    known_colours = [k for k, i in items.items() if i.colours.state == 'observed' and 'multicoloured' not in i.colours.values]
    if len(colour_groups) >= 2 and len(known_colours) >= 2:
        claim('colour_coordination', 'positive', 'colour_contrast', known_colours,
              f'The contrast among {", ".join(sorted(colour_groups))} in your {names(known_colours)} gives the pieces a distinct palette structure. The AI reads this as deliberate contrast, not a colour-count penalty.', opposite='palette-contrast')
        claim('colour_coordination', 'concern', 'contrast_tradeoff', known_colours,
              f'The different colour blocks in your {names(known_colours)} can read as separate pieces rather than a continuous palette. If tonal continuity is your aim, the AI sees that separation as the tradeoff; it is not treating colour variety itself as a flaw.', opposite='palette-contrast')
    accents = set(colour_groups) - NEUTRALS
    if len(accents) >= 2:
        keys = [k for k in known_colours if set(items[k].colours.values) & accents]
        claim('colour_coordination', 'concern', 'colour_competition', keys,
              f'The {", ".join(sorted(accents))} colour groups in your {names(keys)} could compete for visual focus. This is a subjective tradeoff if you want one clear palette emphasis.')
        tip(keys, f'If you want a quieter palette, consider letting one of the already recorded {", ".join(sorted(accents))} colours lead and reducing the others in a hypothetical outfit change; no replacement is claimed to be owned.')

    style_groups = {}
    for key, item in items.items():
        if getattr(item, 'style', None) is not None and item.style.state == 'observed':
            for style in item.style.values: style_groups.setdefault(style, []).append(key)
    for style, keys in sorted(style_groups.items()):
        if len(keys) >= 2:
            claim('style_consistency', 'positive', 'shared_style', keys,
                  f'The reviewed {style.replace("_", " ")} appearance is shared by your {names(keys)}, giving those pieces a consistent style direction.', ('style',))
    styled = [k for k in items if f'{k}.style' in facts]
    style_conflict = any(set(items[a].style.values).isdisjoint(items[b].style.values)
                         for n, a in enumerate(styled) for b in styled[n+1:])
    if style_conflict:
        description = '; '.join(f'{names([k])}: {" / ".join(items[k].style.values).replace("_", " ")}' for k in styled)
        claim('style_consistency', 'concern', 'style_mix', styled,
              f'The recorded appearance directions differ ({description}). For {context}, the AI sees a less unified look unless that contrast is intentional.', ('style',))
        tip(styled, f'For {context}, decide which of the reviewed styles in your {names(styled)} you want to lead. A hypothetical change toward that direction could make the combination more consistent.', ('style',))

    # An occasion claim names reviewed appearance evidence. It never infers
    # material, comfort, institutional requirements or an unstated dress code.
    explicit_values = {x.replace(' ', '_') for x in (occasion.dress_code, occasion.formality) if x}
    explicit = next(iter(explicit_values)) if len(explicit_values) == 1 else None
    for style, group in sorted(style_groups.items()):
        keys = list(group)
        if not any(items[k].role in ('upper', 'lower', 'one_piece', 'outerwear') for k in keys): continue
        if explicit_values:
            side = 'positive' if style == explicit else 'concern'
            text = (f'Your explicitly requested {explicit.replace("_", " ")} appearance is consistent with the reviewed {style.replace("_", " ")} styling of your {names(keys)}. This is a visible-style comparison, not certification of venue compliance.'
                    if side == 'positive' else f'The reviewed {style.replace("_", " ")} appearance of your {names(keys)} differs from the explicit {" / ".join(sorted(explicit_values)).replace("_", " ")} request. That difference is the specific concern, not an invented occasion rule.')
            claim('occasion_suitability', side, 'explicit_style_comparison', keys, text, ('style',))
            continue
        direction = 'low-key' if style in ('casual', 'minimal') else 'polished' if style in ('formal', 'smart_casual', 'classic') else 'distinctive'
        opposite = 'occasion:' + style + ':' + ','.join(keys)
        claim('occasion_suitability', 'positive', 'occasion_alignment', keys,
              f'The reviewed {style.replace("_", " ")} styling of your {names(keys)} offers a {direction} way to dress for {context}. The AI considers that appearance aligned with the stated activity; this is not a venue or dress-code certification.', ('style',), opposite=opposite)
        claim('occasion_suitability', 'concern', 'occasion_tension', keys,
              f'The AI sees the reviewed {style.replace("_", " ")} direction of your {names(keys)} as a possible mismatch for {context}. Consider a different appearance direction only if it better fits your goal; no unspoken dress code is imposed.', ('style',), opposite=opposite)

    pattern_groups = {}
    for key, item in items.items():
        if item.pattern.state == 'observed': pattern_groups.setdefault(item.pattern.values[0], []).append(key)
    for pattern, keys in sorted(pattern_groups.items()):
        if len(keys) >= 2 or pattern == 'plain':
            text = (f'The confirmed plain pattern of your {names(keys)} keeps those pieces visually simple; hidden texture or fabric is not assumed.' if pattern == 'plain' else
                    f'The {pattern} pattern repeats across your {names(keys)}, giving those visible patterns a common motif.')
            claim('pattern_layering', 'positive', 'pattern_link', keys, text, ('pattern',))
    plain = pattern_groups.get('plain', [])
    patterned = [k for pat, keys in pattern_groups.items() if pat != 'plain' for k in keys]
    if plain and patterned:
        keys = plain + patterned
        claim('pattern_layering', 'positive', 'plain_balance', keys,
              f'Your plain {names(plain)} gives the recorded patterns in your {names(patterned)} a quieter neighbour, rather than introducing a different pattern on every piece.', ('pattern',))
    if len(set(pattern_groups) - {'plain'}) >= 2:
        claim('pattern_layering', 'concern', 'pattern_competition', patterned,
              f'Different recorded patterns in your {names(patterned)} could split attention. The AI considers this a tradeoff if one clear pattern focus is your goal.', ('pattern',))
        tip(patterned, f'If you want less pattern competition, consider replacing one of your {names(patterned)} with a hypothetical plain alternative. This is a proposed change, not another observed or owned garment.', ('pattern',))
    observed_layers = [(n, l) for n, l in enumerate(p.layering, 1) if l.state == 'observed']
    if observed_layers:
        layer_keys = list(dict.fromkeys(k for _, l in observed_layers for k, id in aliases.items() if id in (l.over, l.under)))
        desc = '; '.join(f'{label(next(i for i in p.items if i.id==l.over))} over {label(next(i for i in p.items if i.id==l.under))}' for _, l in observed_layers)
        claim('pattern_layering', 'positive', 'layer_structure', layer_keys,
              f'The confirmed arrangement ({desc}) makes the outer/inner relationship explicit. The AI sees a deliberate layer structure; garment bulk and physical fit are not inferred.', extra=[f'layer{n}' for n, _ in observed_layers])
    if any(l.state == 'uncertain' for l in p.layering):
        tip(list(items), f'Before relying on the layering assessment, confirm which of your {names(items)} is actually worn over another. Uncertain layer order is not a fashion flaw.')
    if occasion.dress_code or occasion.formality:
        tip(list(items), f'Your request explicitly specifies {occasion.dress_code or occasion.formality}. Compare your reviewed {names(items)} against the actual organizer requirements; the image does not certify compliance.')

    def unknown(field): return [k for k in items if f'{k}.{field}' not in facts]
    for field in ('role', 'style', 'pattern', 'colours'):
        missing = unknown(field)
        if missing:
            tip(missing, f'To support the {"wearing-position" if field=="role" else field} part of the review, confirm the visible {field.replace("_", " ")} of your {names(missing)} only if you can establish it. Otherwise leave it Unknown.')

    roles = {i.role for i in p.items}
    complete_roles = not unknown('role') and ('one_piece' in roles or {'upper', 'lower'} <= roles)
    feet = getattr(p, 'feet_observation', 'uncertain') in ('shoes_visible', 'bare_feet_visible')
    eligibility = {
        'occasion_suitability': not getattr(occasion, 'appearance_only', False) and complete_roles and not unknown('style') and feet and not occasion.requirements and
            (not explicit_values or (len(explicit_values) == 1 and explicit in STYLES)),
        'colour_coordination': not unknown('colours') and all('multicoloured' not in i.colours.values for i in p.items),
        'style_consistency': not unknown('role') and not unknown('style'),
        'pattern_layering': not unknown('pattern') and all(l.state == 'observed' for l in p.layering),
    }
    missing = {
        'occasion_suitability': (['This broad activity supports visible styling feedback only; physical suitability, performance, protection and event compliance are not established.'] if getattr(occasion, 'appearance_only', False) else []) + (['Confirm a one-piece outfit or upper/lower wearing positions.'] if not complete_roles else []) +
            ([f'Appearance style remains unconfirmed for {names(unknown("style"))}.'] if unknown('style') else []) +
            ([] if feet else ['Footwear or the visible-foot state is unresolved.']) +
            (['Additional request requirements are outside this visual assessment.'] if occasion.requirements else []) +
            (['The explicit appearance requirement cannot be matched safely to the reviewed style labels.'] if explicit_values and (len(explicit_values) != 1 or explicit not in STYLES) else []),
        'colour_coordination': ([f'Named colours remain unconfirmed for {names(unknown("colours"))}.'] if unknown('colours') else []) +
            (['An unspecified multicolour palette cannot support a complete colour rating.'] if any('multicoloured' in i.colours.values for i in p.items) else []),
        'style_consistency': ([f'Wearing positions remain unconfirmed for {names(unknown("role"))}.'] if unknown('role') else []) +
            ([f'Appearance styles remain unconfirmed for {names(unknown("style"))}.'] if unknown('style') else []),
        'pattern_layering': ([f'Patterns remain unconfirmed for {names(unknown("pattern"))}.'] if unknown('pattern') else []) +
            (['Layer order remains uncertain.'] if any(l.state != 'observed' for l in p.layering) else []),
    }
    required = {}
    for dimension, fields in zip(previous.DIMENSIONS, (('role', 'style'), ('colours',), ('role', 'style'), ('pattern',))):
        required[dimension] = sorted({f'{k}.{field}' for k in items for field in fields if f'{k}.{field}' in facts} |
                                     ({f'layer{n}' for n, _ in observed_layers} if dimension == 'pattern_layering' else set()))
    catalog = {'version': 'outfit-review-reasoning-catalog-1.0.0', 'confirmation_sha256': proof.review_sha256,
               'occasion': occasion.model_dump(mode='json'), 'facts': facts, 'claims': claims, 'advice': advice,
               'eligibility': eligibility, 'required': required, 'missing': missing}
    canonical = json.dumps(catalog, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    if len(claims) > 128 or len(advice) > 48 or len(canonical.encode()) > 48000:
        raise ValueError('Review reasoning catalog exceeds the bounded input capacity')
    catalog['sha256'] = sha256(canonical.encode()).hexdigest()
    return proof, p, aliases, catalog


def request_payload(confirmation, occasion):
    _, _, _, c = prepare(confirmation, occasion)
    # Raw user prose is not model instructions. Preserve only typed occasion fields.
    result = {k: c[k] for k in ('facts', 'eligibility', 'required')}
    result.update(version=VERSION, catalog_sha256=c['sha256'],
        occasion={k: getattr(occasion, k) for k in ('context', 'role', 'dress_code', 'formality')},
        additional_requirements=list(occasion.requirements),
        claims=[{k: x[k] for k in ('id', 'dimension', 'side', 'kind', 'text', 'item_refs', 'evidence_refs')} for x in c['claims']],
        advice=[{k: x[k] for k in ('id', 'text', 'item_refs', 'evidence_refs')} for x in c['advice']], anchors=ANCHOR_TEXT)
    if getattr(occasion, 'appearance_only', False):
        result['occasion']['stated_activity'] = occasion.activity.model_dump(mode='json')
        result['occasion']['activity_class'] = occasion.activity_class
        result['occasion']['appearance_only'] = True
        result['occasion']['classification_authority'] = 'fallible_model_hint; stated_activity_is_authoritative; no_clothing_rules_implied'
        result['occasion']['qualifiers'] = [x.model_dump(mode='json') for x in occasion.qualifiers]
        result['occasion']['excluded_activities'] = [x.model_dump(mode='json') for x in occasion.excluded_activities]
    if len(json.dumps(result, ensure_ascii=False).encode()) > 14000:
        raise ValueError('Reasoning input exceeds the bounded model context budget')
    return result


def decoding_schema(confirmation, occasion):
    _, _, _, c = prepare(confirmation, occasion)
    schema = Judgments.model_json_schema()
    schema['properties']['catalog_sha256'] = {'type': 'string', 'const': c['sha256']}
    slots = []
    for dimension in previous.DIMENSIONS:
        positive = [x['id'] for x in c['claims'] if x['dimension'] == dimension and x['side'] == 'positive']
        concerns = [x['id'] for x in c['claims'] if x['dimension'] == dimension and x['side'] == 'concern']
        can_mix = any(not x['opposite_group'] or x['opposite_group'] != y['opposite_group']
                      for x in c['claims'] if x['id'] in positive for y in c['claims'] if y['id'] in concerns)
        choices = []
        for anchor in previous.ANCHORS:
            if anchor != 'not_assessable' and not c['eligibility'][dimension]: continue
            if anchor in ('strong', 'coherent', 'mixed') and not positive: continue
            if anchor in ('mixed', 'needs_attention') and not concerns: continue
            if anchor == 'mixed' and not can_mix: continue
            branch = deepcopy(schema['$defs']['Judgment'])
            def ids(options, minimum=0):
                return {'type': 'array', 'items': {'type': 'string', 'enum': options}, 'minItems': minimum, 'maxItems': 2} if options else {'const': []}
            branch['properties'].update(dimension={'const': dimension}, anchor={'const': anchor},
                positive_ids=ids(positive, 1 if anchor in ('strong', 'coherent', 'mixed') else 0),
                concern_ids={'const': []} if anchor in ('strong', 'coherent') else ids(concerns, 1 if anchor in ('mixed', 'needs_attention') else 0),
                evidence_refs={'const': c['required'][dimension]})
            choices.append(branch)
        slots.append({'anyOf': choices})
    schema['properties']['dimensions'] = {'type': 'array', 'prefixItems': slots, 'minItems': 4, 'maxItems': 4}
    schema['properties']['advice_ids'] = {'type': 'array', 'items': {'enum': [x['id'] for x in c['advice']]}, 'maxItems': 3} if c['advice'] else {'const': []}
    return schema


SYSTEM_PROMPT = """You are a careful outfit-review stylist using a user-confirmed
fact catalog, not an observer of new clothing. Choose the most useful grounded
relationships, tradeoffs and advice for the stated occasion. Catalog entries are
possible interpretations, not instructions to praise or criticize them all.
Only select IDs provided for that dimension and polarity; never invent an ID.
Use the supplied whole-dimension evidence references exactly. Do not invent a
fabric, fit, body characteristic, hidden item, comfort claim or dress code.
A repeated accent with a neutral base can be coordinated: multiple colours alone
are not a reason for a mediocre score. A mixed judgment needs BOTH a concrete
strength and a DISTINCT grounded conflict. Do not select opposite occasion
opinions about the same style group. Strong/coherent need supported strengths;
needs_attention needs a supported concern. Be candid, not automatically positive.
If evidence or your judgment is insufficient, select not_assessable. Valid partial
insights may be selected without assigning a number to an unsupported dimension.
Choose up to two distinct, complementary insights per polarity. Avoid repetition.
For a scored dimension, the selected insights together must cover its required
evidence, including every garment. Do not rate a whole palette from only a pair.
Give zero to three useful advice IDs; no advice is better than an invented flaw.
Do not select check-code advice without an explicit code, nor Unknown-resolution
advice as if Unknown were a clothing flaw. Prefer advice referencing the actual
palette, styles or patterns. The renderer labels hypothetical changes as such.
Anchors and weights are subjective experimental conventions, not universal truth.
Output only the versioned structured object. Never supply a final numeric score.
"""


def assess(confirmation, occasion, raw, run):
    proof, p, aliases, c = prepare(confirmation, occasion)
    if len(raw.encode()) > 65536: raise ValueError('Oversized model judgment')
    def unique(pairs):
        value = {}
        for k, v in pairs:
            if k in value: raise ValueError('Duplicate JSON field')
            value[k] = v
        return value
    json.loads(raw, object_pairs_hook=unique)
    proposal = Judgments.model_validate_json(raw)
    if proposal.catalog_sha256 != c['sha256']: raise ValueError('Wrong confirmed reasoning catalog')
    if {d.dimension for d in proposal.dimensions} != set(previous.DIMENSIONS): raise ValueError('Four unique dimensions required')
    by_id = {x['id']: x for x in c['claims']}
    dimensions, sections, strengths, improvements = [], [], [], []
    for name, weight in zip(previous.DIMENSIONS, previous.WEIGHTS):
        d = next(x for x in proposal.dimensions if x.dimension == name)
        if tuple(c['required'][name]) != d.evidence_refs: raise ValueError('Whole-dimension evidence omitted or changed')
        if len(set(d.positive_ids + d.concern_ids)) != len(d.positive_ids + d.concern_ids): raise ValueError('Repeated rationale')
        chosen = []
        for side, ids in (('positive', d.positive_ids), ('concern', d.concern_ids)):
            for id in ids:
                x = by_id.get(id)
                if x is None or x['dimension'] != name or x['side'] != side: raise ValueError('Invented or wrong-scope rationale')
                chosen.append(x)
        groups = [x['opposite_group'] for x in chosen if x['opposite_group']]
        if len(groups) != len(set(groups)): raise ValueError('Contradictory occasion rationales')
        if d.anchor != 'not_assessable' and not c['eligibility'][name]: raise ValueError('Missing evidence cannot supply a score')
        if d.anchor in ('strong', 'coherent', 'mixed') and not d.positive_ids: raise ValueError('Strength required for this anchor')
        if d.anchor in ('mixed', 'needs_attention') and not d.concern_ids: raise ValueError('A grounded conflict is required')
        if d.anchor in ('strong', 'coherent') and d.concern_ids: raise ValueError('Positive anchor conflicts with selected concerns')
        if d.anchor != 'not_assessable' and not set(c['required'][name]) <= {ref for x in chosen for ref in x['evidence_refs']}:
            raise ValueError('Selected rationale omits required garment evidence')
        number = previous.ANCHORS[d.anchor]
        texts = [x['text'] for x in chosen]
        if number is None:
            missing = c['missing'][name] or ['The AI did not establish a defensible aesthetic judgment.']
            intro = 'No complete rating: ' + ' '.join(missing)
            if texts: intro += ' Limited insight into the confirmed pieces: '
        else:
            intro = f'{d.anchor.replace("_", " ").capitalize()} — {ANCHOR_TEXT[d.anchor]} '
            if d.anchor == 'mixed': intro += 'What works and the tradeoff: '
        explanation = intro + ' '.join(texts)
        item_ids = list(dict.fromkeys(aliases[k] for x in chosen for k in x['item_refs']))
        dimensions.append({'name': name, 'weight_percent': weight, 'score': number, 'anchor': d.anchor,
                           'status': 'not_assessable' if number is None else 'assessed', 'explanation': explanation,
                           'evidence_refs': list(d.evidence_refs), 'rationales': chosen, 'missing_evidence': c['missing'][name]})
        sections.append({'dimension': name, 'text': explanation, 'item_ids': item_ids})
        strengths.extend(x['text'] for x in chosen if x['side'] == 'positive')
        improvements.extend(x['text'] for x in chosen if x['side'] == 'concern')
    if len(set(proposal.advice_ids)) != len(proposal.advice_ids): raise ValueError('Repeated advice')
    by_advice = {x['id']: x for x in c['advice']}
    if any(id not in by_advice for id in proposal.advice_ids): raise ValueError('Invented advice')
    selected_advice = [by_advice[id] for id in proposal.advice_ids]
    complete = all(d['score'] is not None for d in dimensions)
    total = sum((Fraction(d['score'] * d['weight_percent'], 100) for d in dimensions), Fraction()) if complete else None
    unique_text = lambda values: list(dict.fromkeys(values))
    assessed = [d for d in dimensions if d['score'] is not None]
    summary = (f'The AI rates {", ".join(d["name"].replace("_", " ")+" as "+d["anchor"].replace("_", " ") for d in assessed)} for {context_label(occasion)}.'
               if assessed else 'Only limited insights into the confirmed pieces are supported; no complete dimension rating was established.')
    return {'version': 'outfit-review-feedback-1.2.0', 'feedback_source': 'local_model_grounded_anchors',
            'confirmation_sha256': proof.review_sha256, 'occasion': occasion.model_dump(mode='json'),
            'overall_assessment': summary + (' The complete experimental rating is available.' if complete else ' This is a partial review; no overall score is assigned.'),
            'facts': [{'item_id': i.id, 'text': label(i)} for i in p.items], 'sections': sections,
            'strengths': unique_text(strengths) or ['No specific strength was established; this is not a negative assessment.'],
            'potential_improvements': unique_text(improvements), 'suggestions': [x['text'] for x in selected_advice],
            'advice_evidence': selected_advice, 'unknown_details': [f'{i.id}.{field}' for i in p.items for field in ('role', 'colours', 'pattern', 'style')
                if (getattr(i, field) == 'unknown' if field == 'role' else getattr(i, field, None) is None or getattr(i, field).state != 'observed')],
            'limitations': ['Experimental model-selected aesthetic judgments; not validated universal fashion accuracy.',
                'Confirmation records the current review, not verified model prediction accuracy or wardrobe evidence.',
                'No material composition, physical comfort, body or hidden-item inference.'],
            'provenance': provenance(proof.review), 'model_run': run.model_dump(mode='json'), 'raw_judgments': raw,
            'reasoning_catalog': c, 'rubric': {'version': 'outfit-review-experimental-rubric-1.2.0', 'experimental': True,
                'dimensions': dimensions, 'score': round(float(total), 1) if total is not None else None,
                'exact_score': str(total) if total is not None else None, 'weights_redistributed': False,
                'message': 'Experimental outfit assessment' if complete else 'Not enough information to provide a reliable score'}}
