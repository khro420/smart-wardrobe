"""Explicit, value-bound owner naming, separate from extracted RGB/palette."""
import json,hmac
from datetime import datetime
from fastapi import HTTPException
from . import description_projector as description
from app.domain.value_objects.garment_description_evidence import CANONICAL_ENUMS,digest

KEY='owner_colour_family_v1'
CONTRACT='owner-colour-family-1.0.0'
FAMILIES=CANONICAL_ENUMS['primary_colour']


def binding(category,media,primary,attrs):
    return dict(category=category,media_id=media,primary_colour=primary,palette_sha256=digest(attrs.get('color_palette')))


def read(row,owner,*,candidate=False):
    row=dict(row);attrs=description.attributes(row);raw=attrs.get(KEY)
    if raw is None:return dict(state='Absent',family=None)
    invalid=dict(state='Malformed',family=None)
    try:
        if not candidate:
            mirror=json.loads(row['additional_attributes'])
            if not isinstance(mirror,dict) or mirror.get(KEY)!=raw:return invalid
        expected={'contract','owner_id','garment_id','processing_item_id','binding','family','confirmed_at','event'}
        if not isinstance(raw,dict) or set(raw)!=expected or raw['contract']!=CONTRACT or raw['owner_id']!=owner:return invalid
        if raw['family'] is not None and raw['family'] not in FAMILIES:return invalid
        if datetime.fromisoformat(raw['confirmed_at'].replace('Z','+00:00')).tzinfo is None:return invalid
        if candidate:
            if raw['garment_id'] is not None or raw['processing_item_id']!=row['id'] or raw['event']!='candidate_accept':return invalid
        elif raw['garment_id']!=row['id'] or raw['processing_item_id']!=row.get('processing_item_id') or raw['event'] not in ('garment_edit','candidate_accept'):return invalid
        category,media=description.category_media(row,attrs)
        primary=row.get('primary_colour',attrs.get('primary_colour'))
        if raw['binding']!=binding(category,media,primary,attrs):return dict(state='Stale',family=None)
        return dict(state='Known' if raw['family'] else 'Unknown',family=raw['family'],source='owner_confirmed_colour_family',revision=digest(raw))
    except (KeyError,ValueError,TypeError,AttributeError):return invalid


def apply(row,owner,attrs,category,media,primary,action,now,*,candidate=False):
    if action is None:return
    from app.domain.value_objects.requests import OwnerColourFamily
    action=OwnerColourFamily.model_validate(action)
    if not hmac.compare_digest(action.expected_revision,description.revision(row,owner)):
        raise HTTPException(409,'Garment details changed. Reload before confirming the colour family.')
    if read(row,owner,candidate=candidate)['state']=='Malformed':raise HTTPException(422,'Stored colour confirmation is inconsistent; no automatic repair was performed.')
    attrs[KEY]=dict(contract=CONTRACT,owner_id=owner,garment_id=None if candidate else row['id'],
        processing_item_id=row['id'] if candidate else row['processing_item_id'],binding=binding(category,media,primary,attrs),
        family=action.family,confirmed_at=now,event='candidate_accept' if candidate else 'garment_edit')


def transfer(item,owner,attrs,garment_id):
    if KEY not in attrs:return
    probe={**dict(item),'attributes_json':json.dumps(attrs)}
    if read(probe,owner,candidate=True)['state'] not in ('Known','Unknown'):raise HTTPException(409,'Candidate colour confirmation changed. Review it again.')
    attrs[KEY]={**attrs[KEY],'garment_id':garment_id}


def view(row,owner,*,candidate=False):
    result=read(row,owner,candidate=candidate)
    return {**result,'evidence_revision':result.get('revision'),'contract':CONTRACT,
            'revision':description.revision(row,owner),'options':list(FAMILIES)}
