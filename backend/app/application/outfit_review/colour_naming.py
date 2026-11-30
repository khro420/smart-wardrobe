"""Reviewer-only display naming. Never qualified wardrobe/recommender evidence.

Operational sRGB/HLS boundaries are explicit prototype heuristics, not calibrated
colour accuracy. Low-light hue is unstable; neutral/chromatic boundaries abstain.
Raw swatches, coverage and naming alternatives must always remain available.
"""
import colorsys
import re
from .requirement_coverage import digest
from app.domain.value_objects.attribute_conditions import ANCHORS

VERSION='review-shade-naming-1.0.0'
RULES=dict(version=VERSION,very_dark_max_channel=.10,near_black_lightness=.14,
           neutral_saturation=.12,near_black_saturation=.28,grey_min_lightness=.20,
           grey_max_lightness=.88,white_min_lightness=.94,chromatic_min_saturation=.28,
           chromatic_min_lightness=.07,navy_max_lightness=.25,
           hue_bands={'red':[[0,15],[345,360]],'orange':[[20,43]],'yellow':[[48,70]],
                      'green':[[80,165]],'teal':[[170,195]],'blue':[[200,255]],
                      'purple':[[265,295]],'pink':[[305,340]]},
           purpose='editable_review_suggestions_only',validation='prototype_not_human_validated')
POLICY_SHA256=digest(RULES)


def name(value):
    base=dict(version=VERSION,policy_sha256=POLICY_SHA256,suggested_family=None,
              alternatives=[],state='unknown',confirmed=False)
    if type(value) is not str or re.fullmatch(r'#[0-9a-fA-F]{6}',value) is None:
        return dict(base,reason='invalid_hex')
    raw=value.lower();rgb=tuple(int(raw[n:n+2],16)/255 for n in (1,3,5))
    h,l,s=colorsys.rgb_to_hls(*rgb);h*=360
    metrics=dict(hue=h,lightness=l,saturation=s,max_channel=max(rgb))
    def known(family,reason):return dict(base,state='suggested',suggested_family=family,reason=reason,metrics=metrics)
    def unknown(reason,alternatives=()):return dict(base,state='uncertain',reason=reason,alternatives=list(alternatives),metrics=metrics)
    if raw in ANCHORS:return known(ANCHORS[raw],'existing_exact_anchor')
    if max(rgb)<=RULES['very_dark_max_channel']:return known('black','very_dark_shade')
    if l<=RULES['near_black_lightness'] and s<=RULES['near_black_saturation']:
        return known('black','near_black_low_chroma')
    if s<=RULES['neutral_saturation']:
        if l<RULES['grey_min_lightness']:return unknown('black_grey_boundary',('black','grey'))
        if l<=RULES['grey_max_lightness']:return known('grey','neutral_midtone')
        if l<RULES['white_min_lightness']:return unknown('grey_white_boundary',('grey','white'))
        return known('white','neutral_high_lightness')
    if l<RULES['grey_min_lightness'] and s<=RULES['near_black_saturation']:
        return unknown('dark_neutral_boundary',('black','grey'))
    candidates=[colour for colour,bands in RULES['hue_bands'].items() if any(lo<=h<=hi for lo,hi in bands)]
    if s<RULES['chromatic_min_saturation']:return unknown('neutral_chromatic_boundary',('grey',*candidates))
    if l<RULES['chromatic_min_lightness']:return unknown('insufficient_lightness_for_hue',('black',*candidates))
    if len(candidates)!=1:return unknown('hue_boundary')
    family=candidates[0]
    if family=='blue' and l<=RULES['navy_max_lightness']:family='navy'
    return known(family,'chromatic_hue_including_dark_shades')
