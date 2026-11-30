"""Offline inspection of retained Student 1 captures; never an inference runner.

The caller supplies an independently retained capture digest and expected owner,
photo, pixel and model bindings. Hash agreement establishes replay integrity,
not authentication, mask accuracy, person identity or confirmed clothing facts.
The default E17 projection remains strict and offline. E17B separately opts
into unresolved duplicate review, still without model/person authority. This
utility itself has no runner, persistence, endpoint or production registration.
"""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import math
import re

import cv2
import numpy as np
from PIL import Image

from app.application.outfit_review.images import prepare_image
from app.domain.value_objects.garment_attributes import GARMENT_STRUCTURE
from app.infrastructure.ai.cv.extraction.color_analyzer import ColorAnalyzer, VERSION as COLOUR_VERSION

VERSION = 'student1-retained-evidence-e17-0.1.0'
BINDING_FIELDS = {'owner_sha256', 'photo_id', 'stored_png_sha256', 'pixels_sha256', 'model_sha256'}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def unknown():
    return dict(state='unknown', values=[])


def _png(payload, mode):
    if not isinstance(payload, bytes) or not 0 < len(payload) <= 20 * 1024 * 1024:
        raise ValueError('Missing or oversized PNG evidence')
    with Image.open(BytesIO(payload)) as image:
        if (image.format != 'PNG' or image.mode != mode or image.getexif().get(274, 1) != 1
                or image.width * image.height > 25_000_000):
            raise ValueError('Evidence must use its declared oriented PNG pixel grid')
        return np.array(image)


def inspect_capture(capture, image_png, media, *, expected_binding, expected_capture_sha256, allow_identity_review=False, measure_palette=True):
    """Project captured process(include_media=True) output, without loading YOLO.

    Capture = {binding, output}; output rows retain original fields with binary
    crop/mask bytes replaced by *_sha256. `media` is a same-order list of those
    original bytes. Expected values must come from a separately retained source,
    never be recomputed from an untrusted replacement and called verification.
    Only already oriented RGB PNG input is accepted. JPEG archives need an
    explicitly recorded, pixel-preserving decode before this inspection.
    """
    if set(expected_binding) != BINDING_FIELDS or capture.get('binding') != expected_binding:
        raise ValueError('Owner, photo, image or model binding mismatch')
    if any(not re.fullmatch('[0-9a-f]{64}', expected_binding[k]) for k in BINDING_FIELDS - {'photo_id'}):
        raise ValueError('Invalid source digest')
    if not isinstance(expected_binding['photo_id'], str) or not 0 < len(expected_binding['photo_id']) <= 80:
        raise ValueError('Invalid photo identity')
    if digest(capture) != expected_capture_sha256 or sha256(image_png).hexdigest() != expected_binding['stored_png_sha256']:
        raise ValueError('Retained capture or image changed')
    rgb = _png(image_png, 'RGB')
    image, _ = prepare_image(image_png)  # Reuse bounded Student 1 EXIF/RGB decoding.
    if image.oriented_pixels_sha256 != expected_binding['pixels_sha256']:
        raise ValueError('Image pixel identity mismatch')
    output = capture['output']
    rows = output['results']
    if not isinstance(rows, list) or not 0 <= len(rows) <= 24 or output['num_garments'] != len(rows) or len(media) != len(rows):
        raise ValueError('Incomplete captured inventory')
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    proposals, supporting, masks = [], [], []
    seen = set()
    for index, (row, files) in enumerate(zip(rows, media)):
        detection = row['detection']
        name, confidence = detection['class_name'], detection['confidence']
        if name not in GARMENT_STRUCTURE or isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not .25 <= confidence <= 1:
            raise ValueError('Unsupported detector class or confidence')
        box = detection['bounding_box']
        if (len(box) != 4 or any(isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n) for n in box)
                or not 0 <= box[0] < box[2] <= image.width or not 0 <= box[1] < box[3] <= image.height):
            raise ValueError('Invalid source-space detector box')
        for kind in ('mask_png', 'crop_png'):
            payload = files.get(kind)
            if not isinstance(payload, bytes) or sha256(payload).hexdigest() != row.get(kind + '_sha256'):
                raise ValueError('Missing or changed segmentation evidence')
        mask = _png(files['mask_png'], 'L')
        if mask.shape != rgb.shape[:2] or not np.isin(mask, [0, 255]).all() or not np.any(mask):
            raise ValueError('Mask must be nonempty binary segmentation on the exact image grid')
        mask_id = row['mask_png_sha256']
        if mask_id in seen and not allow_identity_review:
            raise ValueError('Duplicate segmentation identity; do not count twice or silently merge')
        seen.add(mask_id)
        ys, xs = np.where(mask > 0)
        x1, y1, x2, y2 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        crop = _png(files['crop_png'], 'RGBA')
        expected_crop = np.dstack((rgb[y1:y2, x1:x2], mask[y1:y2, x1:x2]))
        if crop.shape != expected_crop.shape or not np.array_equal(crop, expected_crop):
            raise ValueError('Crop/alpha does not match the source image and mask')
        # No unmasked path and no empty-mask black sentinel. This is a new CPU
        # measurement on original pixels, separate from the retained canonical
        # 512px palette; neither is an owner-confirmed named colour.
        colour = ColorAnalyzer().extract(bgr, mask) if measure_palette else None
        kind, _ = GARMENT_STRUCTURE[name]
        category = {'top': 'top', 'dress': 'dress', 'bottom': name}.get(kind, 'unknown')
        role = {'top': 'upper', 'dress': 'one_piece', 'bottom': 'lower', 'outerwear': 'outerwear'}[kind]
        source_id = f'student1-{index + 1}'
        proposals.append(dict(id=source_id, source_item_id=source_id, category=category, role=role,
            category_alternatives=[], colours=unknown(), pattern=unknown(), style=unknown(),
            confirmed=False, category_review_required=True))
        supporting.append(dict(source_item_id=source_id, detector_class=name, confidence=confidence,
            detector_box=deepcopy(box), mask_bounds=[x1, y1, x2, y2], mask_sha256=mask_id,
            crop_sha256=row['crop_png_sha256'], foreground_pixels=int(np.count_nonzero(mask)),
            original_attributes=deepcopy(row), source_pixel_palette=colour,
            colour_version=COLOUR_VERSION, authority='algorithm_proposal_not_confirmed',
            mask_quality='unverified_requires_review', occlusion='unknown',
            coordinate_space='oriented_full_image_pixels', palette_space='source_pixels_not_canonical_512' if measure_palette else 'not_remeasured'))
        masks.append(mask > 0)
    overlaps = [dict(first=proposals[i]['id'], second=proposals[j]['id'], pixels=int(np.count_nonzero(masks[i] & masks[j])))
        for i in range(len(masks)) for j in range(i + 1, len(masks)) if np.any(masks[i] & masks[j])]
    return dict(version='student1-reviewable-e17b-0.1.0' if allow_identity_review else VERSION, binding=deepcopy(expected_binding), capture_sha256=expected_capture_sha256,
        capture_provenance=deepcopy(capture.get('provenance', {})),
        usable=False, confirmed=False, garments=proposals, layers=[], supporting=supporting, overlaps=overlaps,
        blocking_issues=['person_and_physical_identity_not_established_by_garment_detector'],
        combination='separate_observer_never_automatically_merged_with_qwen',
        footwear_visibility='unknown', publication='development_unconfirmed_proposals_only' if allow_identity_review else 'withheld_offline_research_only',
        note='No authentication or person-selection authority. Hex palettes are supporting proposals; named colours require review.')
