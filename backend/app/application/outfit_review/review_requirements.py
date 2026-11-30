"""Additive assessment projection; historical coverage and compiled NLP stay intact.

Only exact categories shared by the compiler and observation taxonomies are
comparable targets. No category aliases, material inference or new NLP lives here.
"""
from copy import deepcopy
from typing import get_args

from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS
from .observation_v11 import Category
from . import requirement_coverage as old

VERSION = 'review-assessment-requirements-1.0.1'
OBSERVED_CATEGORIES = frozenset(get_args(Category)) - {'unknown'}
EXACT_TARGETS = OBSERVED_CATEGORIES & frozenset(CANONICAL_ENUMS['category'])


def catalog(occasion, inventory):
    original = old.catalog(occasion, inventory)
    result = deepcopy(original)
    retained, metadata = [], []
    for entry in result['requirements']:
        # This exact compiler annotation is not clothing meaning. Unknown keys,
        # other intent values and all genuine compiled predicates stay visible.
        typed = entry['typed']
        if (entry['pointer'].endswith('/unprojected') and isinstance(typed, dict)
                and typed.get('intent') == 'outfit_recommendation'):
            metadata.append(dict(pointer=entry['pointer'], value={'intent': typed['intent']},
                                 source=deepcopy(entry['source']), source_identity_sha256=entry['identity_sha256']))
            entry['typed'] = {k: v for k, v in typed.items() if k != 'intent'}
            if not entry['typed']:
                continue
        refs = set(entry['evidence_refs'])
        if any(p.get('attribute') == 'category' for p in entry['predicates']):
            for alias in entry['applicable_items']:
                if _confirmed_category(alias, inventory) is not None:
                    refs.add(alias + '.category')
        entry['evidence_refs'] = sorted(refs)
        entry['source_identity_sha256'] = entry.pop('identity_sha256')
        entry['identity_sha256'] = old.digest(dict(projection_version=VERSION, **entry))
        retained.append(entry)
    result.update(version=VERSION, requirements=retained, source_catalog_sha256=original['sha256'],
                  non_requirement_metadata=metadata)
    result['sha256'] = old.digest({k: v for k, v in result.items() if k != 'sha256'})
    return result


def _confirmed_category(alias, inventory):
    key = alias + '.category'
    ref = inventory['references'].get(key, {})
    item = next((i for i in inventory['inventory'] if i['alias'] == alias), None)
    values = inventory['facts'].get(key)
    if (not item or ref.get('state') != 'confirmed' or ref.get('garment_ids') != [item['id']]
            or not isinstance(values, list) or len(values) != 1 or ref.get('value') != values
            or values[0] not in OBSERVED_CATEGORIES):
        return None
    return values[0]


def _predicate(alias, predicate, inventory):
    if predicate.get('attribute') != 'category':
        return old._predicate(alias, predicate, inventory['facts'])
    values = predicate.get('values')
    if (predicate.get('operator') != 'in' or not isinstance(values, list) or not values
            or any(type(v) is not str or v not in EXACT_TARGETS for v in values)):
        return None, 'unsupported_criteria'
    actual = _confirmed_category(alias, inventory)
    if actual is None:
        return None, 'unknown_attributes'
    return actual in values, None


def comparison(entry, inventory):
    if not any(p.get('attribute') == 'category' for p in entry['predicates']):
        return old.comparison(entry, inventory['facts'])
    if entry['scope_uncertain']:
        return None, 'unknown_attributes'
    rows, reasons = [], []
    for alias in entry['applicable_items']:
        tests = [_predicate(alias, p, inventory) for p in entry['predicates']]
        reasons.extend(reason for _, reason in tests if reason)
        rows.append(False if any(v is False for v, _ in tests) else
                    None if any(v is None for v, _ in tests) else True)
    quantifier = entry['quantifier']
    if quantifier == 'exists':
        result = True if True in rows else None if None in rows else False
    elif quantifier == 'none':
        result = False if True in rows else None if None in rows else True
    elif quantifier == 'all_present':
        result = False if False in rows else None if not rows or None in rows else True
    else:
        return None, 'unsupported_criteria'
    return result, next(iter(reasons), 'unknown_attributes') if result is None else None
