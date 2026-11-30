"""One bounded same-garment wish over existing qualified attribute semantics.

No new preference aggregation, scoring weights, taxonomy or guessed facts.
Multiple independent wishes still need an explicit aggregation decision.
"""
from app.domain.value_objects.attribute_conditions import AttributeConditions,AttributeRequestError

def validate_predicates(role,predicates):
    if role not in ('upper','lower','one_piece','outerwear') or not 1<=len(predicates)<=8:
        raise AttributeRequestError('SemanticClarification','unsupported_preference_scope')
    if len({p['attribute'] for p in predicates})!=len(predicates):raise ValueError('Duplicate optional axis')
    for index,p in enumerate(predicates,1):
        if p['id']!=f's{index:02d}':raise ValueError('Noncanonical optional identity')
    AttributeConditions.from_dict(dict(version='attribute-conditions-1.0.0',groups=[dict(id='g01',role=role,quantifier='exists',conditions=[dict(p,id=f'c{i:02d}') for i,p in enumerate(predicates,1)])]))

def check_modality(doc,optional):
    if not optional:return
    for token in doc:
        if token.lemma_ not in ('prefer','love','wish'):continue
        if token.tag_ in ('VBD','VBN') or any(t.dep_=='neg' or t.dep_=='aux' and t.lower_ in ('must','shall') for t in token.children):
            raise AttributeRequestError('SemanticClarification','preference_strength_or_polarity_unresolved')
