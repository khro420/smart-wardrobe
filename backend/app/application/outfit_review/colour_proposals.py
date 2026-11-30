"""Editable palette suggestions, never qualified or user-confirmed evidence."""
from copy import deepcopy
from . import colour_naming

VERSION = 'review-palette-suggestions-1.1.0'


def proposals(projection):
    rows = []
    for support in projection['supporting']:
        palette = support.get('extracted_palette') or support.get('source_pixel_palette') or {}
        rows.append(dict(garment_id=support['source_item_id'], palette=[
            dict(**deepcopy(swatch), **colour_naming.name(swatch['hex']),
                 source='student1_masked_palette', mapping_version=colour_naming.VERSION)
            for swatch in palette.get('palette', [])]))
    return dict(version=VERSION, policy_sha256=colour_naming.POLICY_SHA256, rows=rows,
                qualification='suggestions_only_not_primary_colour_evidence')
