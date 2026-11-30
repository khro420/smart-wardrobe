"""Faithful E18 field transfer. No recognition, colour recalculation or scoring."""
from copy import deepcopy
import math
import re
from app.application.outfit_review import observation_v11 as fields
from .student1_evidence import inspect_capture,unknown

VERSION='student1-complete-transfer-e18-0.1.0'
ALIASES={'pattern':{'stripe':'striped','check':'checked'},
    'sleeve_length':{'short (length)':'short','elbow-length':'elbow','wrist-length':'long','three quarter':'three_quarter'}}
CLASS_SLEEVES={name:length for length,prefix in [('short','short_sleeve_'),('long','long_sleeve_')]
    for name in ('short_sleeve_top','long_sleeve_top','short_sleeve_outwear','long_sleeve_outwear','short_sleeve_dress','long_sleeve_dress') if name.startswith(prefix)}


def fact(raw,field):
    allowed={'pattern':fields.old.PATTERNS,'style':fields.STYLES,'colours':fields.old.COLOURS,
        'sleeve_length':fields.old.SLEEVES,'sleeve_state':fields.old.ROLL}[field]
    if isinstance(raw,str):
        value=ALIASES.get(field,{}).get(raw,raw)
        if value in allowed:return dict(state='observed',values=[value])
    return unknown()


def project(capture,png,media,*,expected_binding,expected_capture_sha256):
    result=inspect_capture(capture,png,media,expected_binding=expected_binding,
        expected_capture_sha256=expected_capture_sha256,allow_identity_review=True,measure_palette=False)
    result['version']=VERSION
    result['publication']='unconfirmed_student1_proposals_not_automatic_user_facts'
    for garment,support,row in zip(result['garments'],result['supporting'],capture['output']['results']):
        optional=row.get('optional_attributes') or {}
        core=row.get('attributes') or {};manual=row.get('manual') or {}
        source={**core,**{k:v for k,v in manual.items() if v is not None},**optional}
        visible=optional.get('fashionpedia_visible_attributes') or {}
        for field in ('pattern','style','sleeve_length','sleeve_state'):
            raw=source.get(field)
            if raw is None and isinstance(visible.get(field),dict):raw=visible[field].get('value')
            garment[field]=fact(raw,field)
        declared=CLASS_SLEEVES.get(row['detection']['class_name'])
        if declared:
            reported=garment['sleeve_length']['values']
            options=list(dict.fromkeys([declared,*reported]))
            garment['sleeve_length']=dict(state='uncertain' if len(options)>1 else 'observed',values=options)
        # Same lower-garment applicability as current wardrobe processing.
        # Raw head values stay in the capture; they are not silently erased.
        if garment['role'] not in ('upper','outerwear','one_piece'):
            garment['sleeve_length']=unknown();garment['sleeve_state']=unknown()
        colours=(row.get('color') or {})
        palette=[]
        for value in colours.get('color_palette',[]):
            colour=value.get('hex');pct=value.get('coverage')
            if (not isinstance(colour,str) or not re.fullmatch('#[0-9a-fA-F]{6}',colour)
                or isinstance(pct,bool) or not isinstance(pct,(int,float)) or not math.isfinite(pct) or not 0<=pct<=1):
                raise ValueError('Malformed original Student 1 palette')
            palette.append(dict(hex=colour,percentage=pct))
        if len(palette)>5 or sum(p['percentage'] for p in palette)>1.001:
            raise ValueError('Invalid original Student 1 palette mass')
        # Preserve all original fields, including unknown/unmapped values,
        # model-head confidence, embeddings and source metadata. Display uses
        # the actual canonical pipeline palette, never the E17 remeasurement.
        support['extracted_palette']=dict(palette=palette,primary_color=colours.get('primary_color'),
            color_temperature=colours.get('color_temperature'),is_dominant=colours.get('is_dominant'))
        support['palette_space']='original_student1_canonical_output'
        support['unmapped_attributes']=deepcopy(source)
        support['field_transfer']='exact_supported_values_and_documented_label_correspondences_unconfirmed'
    return result


def reconstruct(capture,png,media,**bindings):
    if capture.get('provenance',{}).get('integration_version')==VERSION:
        return project(capture,png,media,**bindings)
    return inspect_capture(capture,png,media,allow_identity_review=True,**bindings)
