"""Synthetic pixels exercise software binding, never recognition accuracy."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import builtins
import json
from pathlib import Path
import socket
import sqlite3
import subprocess

import numpy as np
from PIL import Image
import pytest

from app.application.outfit_review.images import prepare_image
from app.development.outfit_review_pilot import student1_evidence as adapter


def png(array, mode=None):
    stream = BytesIO()
    Image.fromarray(array, mode=mode).save(stream, format='PNG')
    return stream.getvalue()


@pytest.fixture(autouse=True)
def no_execution(monkeypatch):
    original = builtins.__import__
    def guarded(name, *args, **kwargs):
        if name.split('.')[0] in ('torch', 'transformers', 'ultralytics'):
            raise AssertionError('No model runtime imports in CPU adapter')
        return original(name, *args, **kwargs)
    def forbidden(*args, **kwargs):
        raise AssertionError('No worker, network or database')
    monkeypatch.setattr(builtins, '__import__', guarded)
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(sqlite3, 'connect', forbidden)


@pytest.fixture
def source():
    rgb = np.full((192, 128, 3), 255, dtype=np.uint8)
    rgb[40:80, 30:70] = 0
    rgb[80:120, 30:70] = [255, 0, 0]
    mask = np.zeros(rgb.shape[:2], dtype=np.uint8)
    mask[40:120, 30:70] = 255
    image = png(rgb)
    identity, _ = prepare_image(image)
    files = dict(mask_png=png(mask), crop_png=png(np.dstack((rgb[40:120, 30:70], mask[40:120, 30:70]))))
    row = dict(detection=dict(class_id=0, class_name='short_sleeve_top', confidence=.9, bounding_box=[30, 40, 70, 120]),
        attributes=dict(garment_type='top', layering_index=0), manual=dict(style=None, material=None, fit=None),
        color=dict(primary_color='#000000', color_palette=[]), image_info=dict(canonical_size=512),
        **{k+'_sha256': sha256(v).hexdigest() for k, v in files.items()})
    binding = dict(owner_sha256=sha256(b'CPU_OWNER').hexdigest(), photo_id='CPU_PHOTO',
        stored_png_sha256=sha256(image).hexdigest(), pixels_sha256=identity.oriented_pixels_sha256, model_sha256='a'*64)
    capture = dict(binding=deepcopy(binding), output=dict(num_garments=1, results=[row]))
    return dict(capture=capture, image=image, media=[files], binding=binding)


def inspect(source, **kwargs):
    return adapter.inspect_capture(source['capture'], source['image'], source['media'],
        expected_binding=source['binding'], expected_capture_sha256=adapter.digest(source['capture']), **kwargs)


def test_black_and_secondary_colour_preserved_background_excluded_and_deterministic(source):
    before = deepcopy(source)
    output = inspect(source)
    palette = output['supporting'][0]['source_pixel_palette']['palette']
    assert {(p['hex'], p['percentage']) for p in palette} == {('#000000', .5), ('#ff0000', .5)}
    assert output == inspect(source) and source == before
    assert sum(p['percentage'] for p in palette) == 1
    assert output['supporting'][0]['foreground_pixels'] == 3200
    assert output['supporting'][0]['original_attributes'] == source['capture']['output']['results'][0]
    assert output['supporting'][0]['palette_space'] == 'source_pixels_not_canonical_512'


def test_unknowns_no_fabricated_layering_and_unconfirmed_source_binding(source):
    output = inspect(source)
    row = output['garments'][0]
    assert (row['category'], row['role']) == ('top', 'upper')
    assert all(row[f] == dict(state='unknown', values=[]) for f in ('colours', 'pattern', 'style'))
    assert not output['usable'] and not output['confirmed'] and output['layers'] == []
    assert output['binding'] == source['binding'] and output['capture_sha256'] == adapter.digest(source['capture'])
    assert 'person_and_physical_identity_not_established_by_garment_detector' in output['blocking_issues']


@pytest.mark.parametrize('name,category,role', [('shorts','shorts','lower'), ('trousers','trousers','lower'),
    ('skirt','skirt','lower'), ('long_sleeve_top','top','upper'), ('long_sleeve_dress','dress','one_piece'),
    ('long_sleeve_outwear','unknown','outerwear')])
def test_mapping_never_broadens_into_shirt_jersey_jacket_or_footwear(source, name, category, role):
    source['capture']['output']['results'][0]['detection']['class_name'] = name
    row = inspect(source)['garments'][0]
    assert (row['category'], row['role']) == (category, role)
    assert row['category_review_required'] and row['category_alternatives'] == []


@pytest.mark.parametrize('name', ['socks', 'footwear', 'jersey', 'Unclassified garment'])
def test_unsupported_classes_and_fallback_are_not_invented(source, name):
    source['capture']['output']['results'][0]['detection']['class_name'] = name
    with pytest.raises(ValueError, match='Unsupported detector'):
        inspect(source)


@pytest.mark.parametrize('field', ['owner_sha256','photo_id','stored_png_sha256','pixels_sha256','model_sha256'])
def test_expected_owner_photo_model_and_image_cannot_be_replaced(source, field):
    source['capture']['binding'][field] = 'b'*64
    with pytest.raises(ValueError, match='binding mismatch'):
        inspect(source)


def test_replaced_source_bytes_and_pixel_identity_fail_closed(source):
    source['image'] = png(np.full((192,128,3), 25, dtype=np.uint8))
    with pytest.raises(ValueError, match='image changed'):
        inspect(source)
    source['binding']['stored_png_sha256'] = sha256(source['image']).hexdigest()
    source['capture']['binding'] = deepcopy(source['binding'])
    with pytest.raises(ValueError, match='pixel identity'):
        inspect(source)


def test_retained_record_digest_is_independent_of_replaced_json(source):
    original = adapter.digest(source['capture'])
    source['capture']['output']['results'][0]['detection']['class_name'] = 'shorts'
    with pytest.raises(ValueError, match='capture or image changed'):
        adapter.inspect_capture(source['capture'],source['image'],source['media'],
            expected_binding=source['binding'],expected_capture_sha256=original)


def test_all_black_is_a_real_nonempty_measurement_not_the_empty_mask_sentinel(source):
    rgb = np.array(Image.open(BytesIO(source['image'])))
    rgb[40:120,30:70] = 0
    source['image'] = png(rgb)
    identity, _ = prepare_image(source['image'])
    source['binding'].update(stored_png_sha256=sha256(source['image']).hexdigest(),pixels_sha256=identity.oriented_pixels_sha256)
    source['capture']['binding'] = deepcopy(source['binding'])
    mask = np.array(Image.open(BytesIO(source['media'][0]['mask_png'])))
    crop = png(np.dstack((rgb[40:120,30:70], mask[40:120,30:70])))
    source['media'][0]['crop_png'] = crop
    source['capture']['output']['results'][0]['crop_png_sha256'] = sha256(crop).hexdigest()
    output = inspect(source)
    assert output['supporting'][0]['foreground_pixels'] == 3200
    assert output['supporting'][0]['source_pixel_palette']['palette'] == [dict(hex='#000000',rgb=[0,0,0],percentage=1.0)]


@pytest.mark.parametrize('change', ['orientation','rgb_mask','non_png'])
def test_no_implicit_grid_rotation_conversion_or_rectangular_box_substitution(source, change):
    if change == 'orientation':
        image = Image.open(BytesIO(source['image']))
        exif = Image.Exif();exif[274] = 6
        stream = BytesIO();image.save(stream,format='PNG',exif=exif)
        source['image'] = stream.getvalue()
        source['binding']['stored_png_sha256'] = sha256(source['image']).hexdigest()
        source['capture']['binding'] = deepcopy(source['binding'])
    else:
        if change == 'rgb_mask':
            mask = np.array(Image.open(BytesIO(source['media'][0]['mask_png'])))
            value = png(np.dstack((mask,mask,mask)))
        else:
            stream = BytesIO();Image.new('L',(128,192),255).save(stream,format='JPEG');value=stream.getvalue()
        source['media'][0]['mask_png'] = value
        source['capture']['output']['results'][0]['mask_png_sha256'] = sha256(value).hexdigest()
    with pytest.raises(ValueError,match='oriented PNG pixel grid'):
        inspect(source)


def test_missing_model_provenance_refuses(source):
    del source['binding']['model_sha256']
    source['capture']['binding'] = deepcopy(source['binding'])
    with pytest.raises(ValueError,match='binding mismatch'):
        inspect(source)


@pytest.mark.parametrize('change', ['missing_row','missing_media','count'])
def test_incomplete_inventory_refuses_without_dropping_garments(source,change):
    if change == 'missing_row': source['capture']['output']['results'] = []
    if change == 'missing_media': source['media'] = []
    if change == 'count': source['capture']['output']['num_garments'] = 2
    with pytest.raises(ValueError,match='Incomplete captured inventory'):
        inspect(source)


def test_conflicting_qwen_and_yolo_sources_are_not_merged(source):
    qwen = dict(id='ai1',category='jersey',category_alternatives=['t_shirt'],
        colours=dict(state='uncertain',values=['black','red']))
    before = deepcopy(qwen)
    source['capture']['provenance'] = dict(runtime='CPU_ARCHIVE_ONLY',weights_name='best.pt')
    output = inspect(source)
    assert qwen == before and output['garments'][0]['category'] == 'top'
    assert output['combination'] == 'separate_observer_never_automatically_merged_with_qwen'
    assert output['capture_provenance'] == source['capture']['provenance']


@pytest.mark.parametrize('change', ['missing','wrong_hash','wrong_size','empty','nonbinary','crop_alpha','crop_rgb','crop_size'])
def test_invalid_segmentation_never_uses_box_or_unmasked_fallback(source, change):
    files = source['media'][0]
    row = source['capture']['output']['results'][0]
    if change == 'missing':
        del files['mask_png']
    elif change == 'wrong_hash':
        files['mask_png'] = b'changed'
    elif change in ('wrong_size','empty','nonbinary'):
        shape = (128,192) if change == 'wrong_size' else (192,128)
        files['mask_png'] = png(np.full(shape, 0 if change == 'empty' else 127 if change == 'nonbinary' else 255, dtype=np.uint8))
        row['mask_png_sha256'] = sha256(files['mask_png']).hexdigest()
    else:
        crop = np.array(Image.open(BytesIO(files['crop_png'])))
        if change == 'crop_alpha': crop[0,0,3] = 0
        if change == 'crop_rgb': crop[0,0,:3] = 25
        if change == 'crop_size': crop = crop[:-1]
        files['crop_png'] = png(crop)
        row['crop_png_sha256'] = sha256(files['crop_png']).hexdigest()
    with pytest.raises(ValueError):
        inspect(source)


def test_duplicate_physical_evidence_is_not_two_garments(source):
    source['capture']['output']['results'] *= 2
    source['capture']['output']['num_garments'] = 2
    source['media'] *= 2
    with pytest.raises(ValueError, match='Duplicate segmentation'):
        inspect(source)


def test_overlapping_detections_remain_separate_and_flagged_not_resolved(source):
    files = source['media'][0]
    rgb = np.array(Image.open(BytesIO(source['image'])))
    mask = np.zeros(rgb.shape[:2], dtype=np.uint8); mask[60:100,40:80] = 255
    second = dict(mask_png=png(mask),crop_png=png(np.dstack((rgb[60:100,40:80],mask[60:100,40:80]))))
    row = deepcopy(source['capture']['output']['results'][0])
    row['detection'].update(class_name='shorts', bounding_box=[40,60,80,100])
    row.update({k+'_sha256':sha256(v).hexdigest() for k,v in second.items()})
    source['capture']['output'] = dict(num_garments=2,results=[source['capture']['output']['results'][0],row])
    source['media'].append(second)
    output = inspect(source)
    assert len(output['garments']) == 2 and output['overlaps'] == [dict(first='student1-1',second='student1-2',pixels=1200)]
    assert not output['usable'] and not output['layers']


def test_raw_manual_predictions_are_never_owner_confirmation_and_user_edits_do_not_rewrite_source(source):
    source['capture']['output']['results'][0]['manual']['style'] = 'sporty'
    output = inspect(source)
    draft = deepcopy(output['garments'])
    draft[0]['category'] = 'jersey'
    draft[0]['colours'] = dict(state='observed',values=['black','red'])
    assert output['garments'][0]['category'] == 'top'
    assert output['garments'][0]['style']['state'] == 'unknown'
    assert source['capture']['output']['results'][0]['detection']['class_name'] == 'short_sleeve_top'
    assert inspect(source) == output  # Projection never updates any user draft.


def test_no_qwen_identity_merge_or_production_formal_registration():
    root = Path(__file__).resolve().parents[1]
    paths = [root/'app/api/outfit_review_pilot_routes.py', root/'app/api/outfit_review_routes.py',
             root/'app/development/outfit_review_pilot/analysis.py', root/'app/development/outfit_review_pilot/store.py']
    assert all('student1_evidence' not in p.read_text(encoding='utf-8') for p in paths)
    text = Path(adapter.__file__).read_text(encoding='utf-8')
    assert 'GarmentPipeline' not in text and 'get_garment_adapter' not in text
    assert not any(token in text for token in ('subprocess.', 'sqlite3.', 'Popen(', 'YOLO('))
