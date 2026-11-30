"""One execution contract over the existing typed attributes, not new fashion rules.

Historical signed catalogues retain their exact registered resource identities
and field limits. Current execution uses the same typed values and evidence
qualifier for mandatory conditions and optional preferences.
"""
from functools import lru_cache
from pathlib import Path
import hashlib,json
from app.domain.value_objects.attribute_conditions import AttributeConditions,FIELDS

VERSION='recommendation-attribute-support-1.0.0'
LEGACY_SHA256='878041f09e1bf99ef1847c12d2cf82db263022b173afe1956f03c88564a1c40d'

@lru_cache(None)
def legacy():
    raw=Path(__file__).with_name('config').joinpath('registered_attribute_legacy_resources.v1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=LEGACY_SHA256:raise ValueError('Changed historical attribute resources')
    return json.loads(raw)

def legacy_resource(value,version=None):
    pinned=legacy()['resources']
    return version in pinned and value==pinned[version] if version else any(value==v for v in pinned.values())

def accepts_resources(value,current,version):
    return value==current or legacy_resource(value,version)

def identity():
    return hashlib.sha256(Path(__file__).read_bytes()+LEGACY_SHA256.encode()).hexdigest()

def capabilities():
    return dict(version=VERSION,sha256=identity(),mandatory_fields=sorted(FIELDS),preference_fields=sorted(FIELDS),
                source='qualified_confirmed_garment_evidence',unknown='unresolved_not_satisfied',
                interpretation='Execution support is separate from active natural-language grammar coverage.')

def validate(data,catalog=None):
    hard=data.get('hard_intent')
    conditions=hard['conditions'] if hard else None
    groups=AttributeConditions.from_dict(conditions).to_dict()['groups'] if conditions else []
    optional=data.get('optional');optional_groups=[]
    if optional:
        document=dict(version='attribute-conditions-1.0.0',groups=[dict(id='g01',role=optional['role'],quantifier='exists',conditions=[dict(id=f'c{i:02d}',attribute=p['attribute'],operator=p['operator'],values=p['values']) for i,p in enumerate(optional['predicates'],1)])])
        optional_groups=AttributeConditions.from_dict(document).to_dict()['groups']
    allowed=set(legacy()['legacy_fields']) if catalog and legacy_resource(catalog.get('resources')) else FIELDS
    if any(p['attribute'] not in allowed for g in groups for p in g['conditions']):
        raise ValueError('Attribute not supported by this catalogue contract')
    # Historical context execution already evaluated typed optional fields
    # without the narrower hard-field list. Preserve that signed-reader path.
    optional_allowed=FIELDS if data.get('request',{}).get('context') else allowed
    if any(p['attribute'] not in optional_allowed for g in optional_groups for p in g['conditions']):
        raise ValueError('Preference not supported by this catalogue contract')
