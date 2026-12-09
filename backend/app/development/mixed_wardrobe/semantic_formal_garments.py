"""Source-bound nominal exclusions, garment families and mandatory references.

The earlier compilers remain immutable. This version delegates all unaffected
language to them and projects only independently bound clothing relations.
"""
from copy import deepcopy
import re

from . import semantic_corrected_garments as previous
from . import semantic_dialogue_relations as relations
from . import semantic_typed_source as legacy
from .semantic_requested_actions import subjects, negative
from app.domain.value_objects.garment_attributes import GARMENT_STRUCTURE
from app.domain.value_objects.attribute_conditions import AttributeRequestError, encode


class RequestClarification(AttributeRequestError):
    def __init__(self, status, reason, question, **details):
        super().__init__(status, reason)
        self.clarification = dict(version='formal-request-clarification-1.0.0',
            question=question, submit_complete_request=True, **details)


FAMILIES = {
    'jacket': ('outerwear', 'outerwear'),
    'outerwear': ('outerwear', 'outerwear'),
    'dress': ('one_piece', 'dress'),
    'dresses': ('one_piece', 'dress'),
}
NAMES = dict(legacy.NOUNS, pants=('lower', 'trousers'))
NAMES.update({word: (role, None) for word, (role, _) in FAMILIES.items()})
VAGUE = frozenset(('nice', 'good', 'attractive', 'stylish'))


def categories(word):
    if word in FAMILIES:
        return sorted(k for k, (group, _) in GARMENT_STRUCTURE.items()
                      if group == FAMILIES[word][1])
    if word == 'shirt':
        return legacy.SHIRTS
    role, value = NAMES[word]
    if value:
        return [value]
    return sorted(k for k, (group, _) in GARMENT_STRUCTURE.items()
                  if group == {'upper': 'top', 'lower': 'bottom'}[role])


def owned_command(token):
    """A nominal object must belong to an existing first-person/selection act."""
    verbs = [v for v in token.ancestors if v.pos_ in ('VERB', 'AUX')]
    if not verbs:
        return False
    for verb in verbs:
        if verb.lemma_ not in ('wear', 'want', 'need', 'recommend', 'suggest',
                               'give', 'choose', 'pick', 'find', 'include'):
            return False
        if negative(verb):
            return False
        actors = subjects(verb)
        if actors:
            allowed = ('i', 'we') if verb.lemma_ in ('wear', 'want', 'need') else ('you',)
            return len(actors) == 1 and actors[0].lower_ in allowed
    return verbs[-1].lemma_ in ('recommend', 'suggest', 'give', 'choose', 'pick', 'find', 'include', 'wear')


def garments(text, doc):
    heads = {t.i: (t, NAMES[t.lower_]) for t in doc
             if t.lower_ in NAMES and text[t.idx:t.idx+len(t)].strip()
             and t.pos_ in ('NOUN', 'PROPN') and t.head.lemma_ != 'code'}
    matches = relations.descriptors(text, doc)
    work = list(text)
    additions, references, claimed, units = [], [], [], []

    def mask(a, b, reason):
        work[a:b] = ' ' * (b-a)
        claimed.append(dict(start=a, end=b, reason=reason))

    def descriptors(head):
        found = []
        for a, b, field, value in matches:
            ts = [t for t in doc if a <= t.idx < t.idx+len(t) <= b]
            if ts and relations.resolve_target(ts[-1], heads, doc)[0] == head:
                found.append((a, b, field, value))
        return found

    def target(head, values, *, include_category=True):
        cs = [('category', 'in', categories(head.lower_), [(head.idx, head.idx+len(head))])] if include_category else []
        if head.lower_ == 'jeans' and include_category:
            cs.append(('material', 'contains_any', ['denim'], [(head.idx, head.idx+len(head))]))
        for field in dict.fromkeys(x[2] for x in values):
            rows = [x for x in values if x[2] == field]
            distinct = sorted({x[3] for x in rows})
            if len(distinct) > 1 and not any(t.lower_ == 'or' and min(x[0] for x in rows) < t.idx < max(x[1] for x in rows) for t in doc):
                legacy.refuse('semantic_modifier_scope')
            cs.append((field, 'contains_any' if field in ('style', 'material') else 'in',
                       distinct, [(x[0], x[1]) for x in rows]))
        return cs

    def add(head, values, quantifier, *, include_category=True):
        additions.append((NAMES[head.lower_][0], quantifier, target(head, values, include_category=include_category)))
        if values:
            links = [t for t in doc if t.lower_ == 'or' and min(x[0] for x in values) < t.idx < max(x[1] for x in values)]
            if links and len({x[2] for x in values}) > 1:
                legacy.refuse('ambiguous_compositional_or_scope')
            for link in links:
                mask(link.idx, link.idx+len(link), 'same_attribute_alternative')
        for a, b, _, _ in values:
            mask(a, b, 'bound_garment_attribute')
        mask(head.idx, head.idx+len(head), 'canonical_garment_family')
        a = min([head.idx] + [x[0] for x in values])
        b = max([head.idx+len(head)] + [x[1] for x in values])
        units.append(dict(kind='exclude' if quantifier == 'none' else 'hard', start=a, end=b))

    # "without" excludes a nominal target, not every modifier preceding it.
    for prep in doc:
        if prep.lemma_ != 'without' or prep.dep_ != 'prep':
            continue
        objects = [t for t in prep.children if t.dep_ == 'pobj' and t.i in heads]
        if len(objects) != 1:
            continue
        head = objects[0]
        if sum(t.i in heads for t in head.subtree) != 1:
            continue  # Existing OR handling retains its previous authority.
        anchor = prep.head
        if anchor.lemma_ not in ('outfit', 'clothes', 'clothing', 'wear', 'want', 'need',
                                'recommend', 'suggest', 'include') and anchor.i not in heads:
            continue
        if not owned_command(head):
            continue
        add(head, descriptors(head), 'none')
        mask(prep.idx, prep.idx+len(prep), 'owned_nominal_exclusion')

    # Canonical category families are derived from the existing taxonomy.
    for head, _ in heads.values():
        if head.lower_ not in FAMILIES or not ''.join(work[head.idx:head.idx+len(head)]).strip():
            continue
        if head.dep_ not in ('dobj', 'obj') or not owned_command(head):
            continue
        add(head, descriptors(head), 'exists')

    # A direct mandatory copular reference retains its exact antecedent role.
    for verb in doc:
        if verb.lemma_ != 'be' or verb.dep_ not in ('ROOT', 'conj'):
            continue
        if not any(t.lemma_ == 'must' and t.dep_ == 'aux' for t in verb.children):
            continue
        neg = [t for t in verb.children if t.dep_ == 'neg' and t.lower_ == 'not']
        actors = subjects(verb)
        if len(neg) != 1 or len(actors) != 1:
            continue
        actor = actors[0]
        if actor.lower_ in ('it', 'they'):
            candidates = [h for h, _ in heads.values() if h.i < actor.i and owned_command(h)]
            if len(candidates) != 1:
                legacy.refuse('semantic_reference_clarification')
            head = candidates[0]
            include_category = head.lower_ != 'top'
        elif actor.i in heads and all(t.lower_ in ('my', 'our', 'the') for t in actor.children if t.dep_ in ('poss', 'det')):
            head = actor
            include_category = True
        else:
            continue
        values = []
        for a, b, field, value in matches:
            ts = [t for t in doc if a <= t.idx < t.idx+len(t) <= b]
            if ts and any(t.head == verb and t.dep_ in ('acomp', 'attr') or t.head.head == verb and t.head.dep_ in ('acomp', 'attr') for t in ts):
                values.append((a, b, field, value))
        if not values:
            continue
        if any(t.lower_ == 'or' and min(x[0] for x in values) < t.idx < max(x[1] for x in values) for t in doc):
            if len({x[2] for x in values}) > 1:
                legacy.refuse('ambiguous_compositional_or_scope')
            for t in doc:
                if t.lower_ == 'or' and min(x[0] for x in values) < t.idx < max(x[1] for x in values):
                    mask(t.idx, t.idx+len(t), 'same_attribute_alternative')
        references.append(dict(role=NAMES[head.lower_][0], antecedent=[head.idx, head.idx+len(head)],
                               subject=[actor.idx, actor.idx+len(actor)], negative=True))
        if actor == head:
            additions.append((NAMES[head.lower_][0], 'exists', target(head, [])))
        additions.append((NAMES[head.lower_][0], 'none', target(head, values, include_category=include_category)))
        for t in verb.children:
            if t in (*actors, *neg) or t.dep_ == 'aux' and t.lemma_ == 'must':
                mask(t.idx, t.idx+len(t), 'mandatory_reference_frame')
        mask(verb.idx, verb.idx+len(verb), 'mandatory_reference_frame')
        mask(actor.idx, actor.idx+len(actor), 'mandatory_reference_frame')
        for a, b, _, _ in values:
            mask(a, b, 'mandatory_reference_attribute')

    # A bounded vague judgement supplies no style value. Keep any known facts.
    for adjective in doc:
        if adjective.lemma_ not in VAGUE or adjective.dep_ != 'amod':
            continue
        head = adjective.head
        if head.lower_ not in ('something', 'anything', 'outfit', 'clothes', 'clothing') and head.i not in heads:
            continue
        if not owned_command(head):
            continue
        mask(adjective.idx, adjective.idx+len(adjective), 'unresolved_appearance_judgement')
        style_heads = {**heads, head.i: (head, ('all_selected', None))}
        clear_style = False
        for a, b, field, _ in matches:
            tokens = [t for t in doc if a <= t.idx < t.idx+len(t) <= b]
            if field == 'style' and tokens and relations.resolve_target(tokens[-1], style_heads, doc)[0] == head:
                clear_style = True
        if not clear_style:
            units.append(dict(kind='vague_appearance', start=adjective.idx, end=adjective.idx+len(adjective)))

    base = previous.garments(''.join(work), doc)
    hard, spans, optional, coverage, old_units, coarse = base
    if not additions:
        return hard, spans, optional, coverage+claimed, old_units+units, coarse
    groups = deepcopy(hard.to_dict()['groups']) if hard else []
    spans = deepcopy(spans)
    for role, quantifier, conditions in additions:
        items = []
        for field, op, values, locations in conditions:
            cid = f'c{sum(len(g["conditions"]) for g in groups)+len(items)+1:02d}'
            items.append(dict(id=cid, attribute=field, operator=op, values=values))
            spans.extend(dict(condition_id=cid, source='nlp', start=a, end=b, text=text[a:b]) for a, b in locations)
        groups.append(dict(id=f'g{len(groups)+1:02d}', role=role, quantifier=quantifier, conditions=items))
    data = dict(version='attribute-conditions-1.0.0', groups=groups)
    try:
        result = legacy.AttributeConditions.from_dict(data)
    except AttributeRequestError as error:
        if error.status != 'AttributeConflict':
            raise
        # The unchanged validator proves the contradiction; presentation merely
        # names its supported values and the already bound garment role.
        question = 'Your mandatory requirements conflict for the same garment; which requirement would you like to keep?'
        for positive in groups:
            if positive['quantifier'] == 'none':
                continue
            for negative_group in groups:
                if negative_group['quantifier'] != 'none' or negative_group['role'] != positive['role']:
                    continue
                required = {encode({k: c[k] for k in ('attribute', 'operator', 'values')}) for c in positive['conditions']}
                forbidden = {encode({k: c[k] for k in ('attribute', 'operator', 'values')}) for c in negative_group['conditions']}
                if forbidden <= required:
                    values = [str(v) for c in negative_group['conditions'] if c['attribute'] != 'category' for v in c['values']]
                    noun = {'upper': 'upper garment', 'lower': 'lower garment', 'outerwear': 'outerwear', 'one_piece': 'dress'}.get(positive['role'], 'garment')
                    if values:
                        question = 'Your '+noun+' requirements conflict: it must match '+', '.join(values)+' but must also not match those same values; which requirement would you like to keep?'
                    break
        raise RequestClarification('AttributeConflict', 'semantic_conflicting_requirements',
            question, mandatory_conditions=data,
            garment_references=references) from error
    return result, spans, optional, coverage+claimed, old_units+units, coarse
