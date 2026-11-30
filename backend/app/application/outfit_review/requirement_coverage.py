"""Review-only projections of already compiled requirements, never new NLP/rules.

This catalog does not determine fashion quality or scores. Exact, representable
appearance comparisons constrain a model's claimed requirement disposition.
Unknown primary colour, composition, fit and performance stay unresolved.
"""
from hashlib import sha256
import json
from app.domain.value_objects.attribute_conditions import ROLES

VERSION = 'outfit-review-requirement-coverage-1.0.0'


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def _span(occasion, source=None):
    raw = occasion.original_text
    if source is None:
        # The legacy adapter retains no mention-level spans. Do not invent one
        # with substring matching. The exact entire request is the coarse span.
        return dict(start=0, end=len(raw), text=raw, precision='whole_request')
    start, end, text = (source.get(k) for k in ('start', 'end', 'text'))
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(raw) or raw[start:end] != text:
        raise ValueError('Requirement source differs from the original request')
    return dict(start=start, end=end, text=text, precision='compiled_clause')


def catalog(occasion, c):
    entries = []

    def add(pointer, value, *, role=None, quantifier=None, predicates=(), optional=False, source=None):
        entry = dict(id=f'req{len(entries)+1}', pointer=pointer, typed=value,
                     source=_span(occasion, source), optional=optional, role=role,
                     quantifier=quantifier, predicates=list(predicates))
        entry['identity_sha256'] = digest(dict(interpretation_sha256=occasion.interpretation_sha256, **entry))
        entries.append(entry)

    def scalar(pointer, value, source=None):
        add(pointer, value, role='all_reviewed', quantifier='all_present', source=source,
            predicates=[dict(attribute='style', operator='contains_any', values=[value])])

    def groups(pointer, value, source):
        if not isinstance(value, dict) or not isinstance(value.get('groups'), list):
            add(pointer, value, source=source)
            return
        # Keep each conjunction and its quantifier intact: do not satisfy
        # different predicates with different garments or flatten OR/negation.
        for n, group in enumerate(value['groups']):
            add(f'{pointer}/groups/{n}', group, role=group.get('role'),
                quantifier=group.get('quantifier'), predicates=group.get('conditions', ()), source=source)

    def optional(pointer, value, source):
        add(pointer, value, role=value.get('role'), quantifier=value.get('quantifier'),
            predicates=value.get('predicates', ()), optional=True, source=source)

    if occasion.dress_code or occasion.formality:
        if occasion.dress_code == occasion.formality:
            scalar('/dress_code+formality', occasion.dress_code)
        else:
            for field in ('dress_code', 'formality'):
                if getattr(occasion, field): scalar('/'+field, getattr(occasion, field))
    for n, encoded in enumerate(occasion.requirements):
        pointer = f'/requirements/{n}'
        if encoded.startswith('Required group: '):
            group = json.loads(encoded.removeprefix('Required group: '))
            groups(pointer, {'groups': [group]}, None)
        elif encoded.startswith('Optional wish (not mandatory): '):
            optional(pointer, json.loads(encoded.removeprefix('Optional wish (not mandatory): ')), None)
        elif encoded.startswith('Required categories: '):
            # These canonical generation categories do not share the observation
            # taxonomy. Preserve them without pretending a category alias proves it.
            add(pointer, encoded)
        else:
            try: value = json.loads(encoded)
            except (ValueError, TypeError): value = None
            if not isinstance(value, dict) or 'request' not in value or 'source' not in value:
                add(pointer, encoded)
                continue
            source = value['source']; _span(occasion, source)
            request = value['request']; count = len(entries)
            if request.get('formality'): scalar(pointer+'/request/formality', request['formality'], source)
            hard = value.get('hard_intent') or {}
            if hard.get('conditions'): groups(pointer+'/hard_intent/conditions', hard['conditions'], source)
            if value.get('optional'): optional(pointer+'/optional', value['optional'], source)
            # Retain unsupported/coarse portions even when a sibling was handled.
            other = {k: v for k, v in request.items() if v not in (None, [], {}) and k not in ('formality', 'occasion', 'context')}
            if other or len(entries) == count: add(pointer+'/unprojected', other or value, source=source)
    if len(entries) > 64: raise ValueError('Requirement coverage exceeds bounded capacity')
    for entry in entries:
        scopes = ROLES.get(entry['role'])
        aliases = [i['alias'] for i in c['inventory']]
        if entry['role'] == 'all_reviewed': applicable = aliases; uncertain = False
        elif scopes is not None:
            applicable = [a for a in aliases if c['facts'].get(a+'.role', ['unknown'])[0] in (*scopes, 'unknown')]
            uncertain = any(a+'.role' not in c['facts'] for a in applicable)
        else: applicable = []; uncertain = True
        entry.update(applicable_items=applicable, scope_uncertain=uncertain)
        refs = []
        for alias in applicable:
            if alias+'.role' in c['facts']: refs.append(alias+'.role')
            for predicate in entry['predicates']:
                field, _ = _field(predicate)
                if field and alias+'.'+field in c['facts']: refs.append(alias+'.'+field)
        entry['evidence_refs'] = sorted(set(refs))
    value = dict(version=VERSION, interpretation_sha256=occasion.interpretation_sha256,
                 confirmation_sha256=c['confirmation_sha256'], requirements=entries)
    value['sha256'] = digest(value)
    return value


def _field(predicate):
    field = predicate.get('attribute')
    # Primary/secondary colour is not established by an unordered colour set.
    # Fit/material/category taxonomy conversions are deliberately not inferred.
    fields = {'style': 'style', 'pattern': 'pattern', 'palette_colour': 'colours', 'sleeve_length': 'sleeve_length'}
    return fields.get(field), predicate.get('operator')


def _predicate(alias, p, facts):
    field, operator = _field(p)
    if not field or operator not in ('in', 'contains_any', 'contains_all'): return None, 'unsupported_criteria'
    values = p.get('values')
    if not isinstance(values, list) or not values or any(type(v) is not str for v in values):
        return None, 'unsupported_criteria'
    source = facts.get(alias+'.'+field)
    if not source or 'multicoloured' in source: return None, 'unknown_attributes'
    # Vocabulary bridges, not model classification or garment-name inference.
    aliases = {'smart casual': 'smart_casual', 'stripe': 'striped', 'check': 'checked',
               'wrist-length': 'long', 'elbow-length': 'elbow'}
    target = {aliases.get(v, v) for v in values}
    known = set(source)
    if field == 'style' and len(known) > 1 and not target <= known:
        return None, 'model_judgment_unresolved'  # Multiple appearance directions can coexist.
    return (target <= known if operator == 'contains_all' else bool(target & known)), None


def comparison(entry, facts):
    """Three-valued same-member comparison, not a numerical fashion judgment."""
    if not entry['predicates']: return None, 'unsupported_criteria'
    if entry['scope_uncertain']: return None, 'unknown_attributes'
    rows = []
    reasons = []
    for alias in entry['applicable_items']:
        tests = [_predicate(alias, p, facts) for p in entry['predicates']]
        reasons.extend(reason for _, reason in tests if reason)
        rows.append(False if any(v is False for v, _ in tests) else None if any(v is None for v, _ in tests) else True)
    q = entry['quantifier']
    if q == 'exists': result = True if True in rows else None if None in rows else False
    elif q == 'none': result = False if True in rows else None if None in rows else True
    elif q == 'all_present': result = False if False in rows else None if not rows or None in rows else True
    else: return None, 'unsupported_criteria'
    return result, next(iter(reasons), 'unknown_attributes') if result is None else None


def validate_decisions(coverage, decisions, c):
    if [d.requirement_id for d in decisions] != [e['id'] for e in coverage['requirements']]:
        raise ValueError('Every compiled requirement needs exactly one ordered disposition')
    records = []
    for entry, decision in zip(coverage['requirements'], decisions):
        if list(decision.evidence_refs) != entry['evidence_refs']:
            raise ValueError('Requirement evidence is incomplete, invented or changed')
        truth, reason = comparison(entry, c['facts'])
        if decision.disposition == 'unresolved':
            if decision.reason != 'model_judgment_unresolved' and not (truth is None and decision.reason == reason):
                raise ValueError('Unresolved reason contradicts available source evidence')
        elif decision.reason != 'recorded_appearance_comparison' or truth is None or truth != (decision.disposition == 'supported_alignment'):
            raise ValueError('Requirement disposition contradicts independently reconstructed appearance evidence')
        records.append({**entry, **decision.model_dump(mode='json')})
    return records


def explain(record, c):
    target = ', '.join('/'.join(map(str, p.get('values', ()))) for p in record['predicates']) or 'the retained requirement'
    labels = {i['alias']: i['label'] for i in c['inventory']}
    details = []
    for ref in record['evidence_refs']:
        alias, field = ref.split('.')
        if field != 'role': details.append(f'{labels[alias]}: {" / ".join(c["facts"][ref])}')
    scope = '; '.join(details)
    strength = 'Optional wish' if record['optional'] else 'Explicit requirement'
    if record['disposition'] == 'unresolved':
        reason = {'unknown_attributes': 'the relevant confirmed attributes or garment scope are unknown',
                  'unsupported_criteria': 'the confirmed visual inventory cannot establish this criterion (such as material, primary colour or performance)',
                  'model_judgment_unresolved': 'the AI did not establish a defensible comparison; this does not mean garment evidence is missing'}[record['reason']]
        return f'{strength} ({target}) remains unresolved: {reason}.'
    effect = 'aligns with' if record['disposition'] == 'supported_alignment' else 'conflicts with'
    return f'{strength} ({target}): the scoped, recorded appearance {effect} that request ({scope}). This is an appearance comparison, not certified event compliance.'
