"""CPU-only candidate preparation, synthetic pixels and retained-source checks.

No model/tensor loading, GPU, network, production records or worker execution.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess

import numpy as np
import pytest

from app.application.outfit_review import output_handling, observation_v11 as visual
from app.application.outfit_review.contract import digest
from app.application.outfit_review.images import prepare_image
from app.development.outfit_review_pilot import analysis, attribute_candidate as candidate
from app.infrastructure.ai.cv.extraction.color_analyzer import ColorAnalyzer
from tests.test_outfit_review_observation import observation, image_bytes
from tests.test_outfit_review_pilot_analysis import mock_prediction


@pytest.fixture(autouse=True)
def no_execution(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('No model, worker, GPU, network or DB in E16C tests')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr(sqlite3,'connect',forbidden)
    monkeypatch.setattr(analysis,'observer',forbidden)


@pytest.fixture
def source():
    png=image_bytes();image,png=prepare_image(png)
    source=output_handling.observe(image,observation().run,json.dumps(mock_prediction()))
    data=dict(state='completed',observation=source.model_dump(mode='json'),observation_sha256=digest(source),
        binding=dict(photo_id='CPU_SOURCE_ONLY',original_sha256=image.original_sha256,
            pixels_sha256=image.oriented_pixels_sha256,stored_png_sha256=sha256(png).hexdigest()))
    return dict(data=data,sha256=analysis.engine().digest(data)),png


def prepared(source):
    record,png=source;plan=candidate.prepare(record,png)
    run=observation().run.model_copy(update={'prompt_sha256':plan['prompt_sha256'],'run_id':'cpu-candidate-fixture-not-real-inference'})
    return plan,run


def test_candidate_is_explicit_versioned_inactive_and_preserves_production_schema(source):
    original=output_handling.decoding_schema();before=deepcopy(source[0])
    plan,_=prepared(source)
    assert 'style' not in original['$defs']['Item']['required']
    assert 'style' in plan['task']['schema']['$defs']['Item']['required']
    expected=deepcopy(original);expected['$defs']['Item']['required'].append('style')
    assert plan['task']['schema']==expected and output_handling.decoding_schema()==original
    assert plan['execution']['authorized'] is False and plan['execution']['maximum_calls']==1
    assert not plan['execution']['automatic_retries'] and not plan['execution']['production_entrypoint']
    assert (plan['execution']['preload_ram_gib'],plan['execution']['runtime_ram_gib'],plan['execution']['free_vram_mib'])==(8,2,512)
    assert plan['execution']['gpu_layers']==32 and plan['execution']['cpu_projector']
    assert plan['execution']['cache_ram']==0 and plan['execution']['image_max_tokens']==1024
    assert plan['image_transform']=='unchanged_oriented_full_image_no_crop_no_mask' and source[0]==before


def test_model_input_contains_only_same_image_and_generic_guidance_not_baseline_answers(source):
    plan,_=prepared(source)
    assert len(plan['task']['messages'])==2
    assert plan['task']['messages'][0]['content']==visual.SYSTEM_PROMPT+candidate.ATTRIBUTE_GUIDANCE
    content=plan['task']['messages'][1]['content']
    assert content[1]=={'type':'text','text':visual.USER_PROMPT}
    assert [item['type'] for item in content]==['image_url','text']
    assert 'source-jersey' not in json.dumps(plan['task']['messages'])
    assert 'jersey: red and black' not in candidate.SYSTEM_PROMPT.lower()
    assert plan['cpu_colour_support']['state']=='unknown' and not plan['cpu_colour_support']['available']


@pytest.mark.parametrize('colours',[['red','black'],['blue','white','red'],['black']])
def test_multiple_and_small_accent_colours_remain_unordered_proposals(source,colours):
    plan,run=prepared(source);value=mock_prediction();value['items'][0]['colours']={'state':'observed','values':colours}
    result=candidate.parse_candidate(plan,json.dumps(value),run)
    assert result['observation']['prediction']['items'][0]['colours']['values']==colours
    assert result['colour_order']=='unordered_no_primary_secondary_authority'
    assert result['publication'].startswith('withheld') and not result['production_activation'] and result['scores'] is None
    assert 'primary_colour' not in result['observation']['prediction']['items'][0]


@pytest.mark.parametrize('pattern',['graphic','plain',None])
def test_graphic_plain_or_unknown_are_preserved_without_forcing_pattern(source,pattern):
    plan,run=prepared(source);value=mock_prediction()
    value['items'][0]['pattern']={'state':'observed','values':[pattern]} if pattern else {'state':'unknown','values':[]}
    result=candidate.parse_candidate(plan,json.dumps(value),run)
    assert result['observation']['prediction']['items'][0]['pattern']==value['items'][0]['pattern']


def test_explicit_unknown_and_uncertain_styles_are_valid_but_omission_is_not(source):
    plan,run=prepared(source);value=mock_prediction()
    for style in [{'state':'unknown','values':[]},{'state':'uncertain','values':['casual','sporty']}]:
        value['items'][0]['style']=style
        assert candidate.parse_candidate(plan,json.dumps(value),run)['observation']['prediction']['items'][0]['style']==style
    del value['items'][0]['style']
    # Historical reader/default unchanged; the candidate must report explicitly.
    assert visual.parse_prediction(json.dumps(value)).items[0].style.state=='unknown'
    with pytest.raises(ValueError,match='explicitly report style'):candidate.parse_candidate(plan,json.dumps(value),run)


def test_wrong_or_conflicting_proposals_do_not_overwrite_baseline_or_claim_truth(source):
    plan,run=prepared(source);before=deepcopy(source[0]);value=mock_prediction()
    value['items'][0]['colours']={'state':'observed','values':['blue']}
    result=candidate.parse_candidate(plan,json.dumps(value),run)
    assert result['observation']['prediction']['items'][0]['colours']['values']==['blue']
    assert source[0]==before and result['publication']=='withheld_research_only_not_user_confirmed'
    # Structural validity does not determine which colour source is visually right.
    assert 'confirmed_facts' not in result and 'merged_attributes' not in result
    value['items'][0]['pattern']={'state':'observed','values':['plain','graphic']}
    with pytest.raises(ValueError):candidate.parse_candidate(plan,json.dumps(value),run)


@pytest.mark.parametrize('change',['image','source_hash','observation_hash','binding'])
def test_preparation_refuses_changed_or_stale_source(source,change):
    record,png=deepcopy(source)
    if change=='image':png=png+b'changed'
    if change=='source_hash':record['sha256']='f'*64
    if change=='observation_hash':record['data']['observation_sha256']='f'*64;record['sha256']=analysis.engine().digest(record['data'])
    if change=='binding':record['data']['binding']['original_sha256']='f'*64;record['sha256']=analysis.engine().digest(record['data'])
    with pytest.raises(ValueError):candidate.prepare(record,png)


@pytest.mark.parametrize('change',['prompt','schema','image_identity','runtime'])
def test_parsing_refuses_plan_or_runtime_substitution(source,change):
    plan,run=prepared(source)
    if change=='prompt':plan['task']['messages'][0]['content']='changed'
    if change=='schema':plan['task']['schema']['$defs']['Item']['required'].remove('style')
    if change=='image_identity':plan['image']['original_sha256']='f'*64
    if change=='runtime':run=run.model_copy(update={'runtime_executable_sha256':'f'*64})
    with pytest.raises(ValueError):candidate.parse_candidate(plan,json.dumps(mock_prediction()),run)


def test_existing_cpu_analyzer_requires_real_mask_to_exclude_background_and_retain_black():
    # Known artificial pixel/mask truth only, not a human outfit evaluation.
    image=np.full((64,64,3),255,dtype=np.uint8);mask=np.zeros((64,64),dtype=np.uint8)
    mask[16:48,16:48]=255;image[16:48,16:32]=(0,0,0);image[16:48,32:48]=(0,0,255)
    analyzer=ColorAnalyzer(num_dominant_colors=3)
    masked=analyzer.extract(image,mask)
    unmasked=analyzer.extract(image,None)
    assert {p['hex'] for p in masked['palette']}=={'#000000','#ff0000'}
    assert all(p['percentage']==.5 for p in masked['palette'])
    assert unmasked['primary_color']=='#ffffff'  # Background dominates the rectangle.
    assert '#000000' not in {p['hex'] for p in unmasked['palette']}  # Existing unmasked black filtering.
    assert all('name' not in p for p in masked['palette'])  # No colour-family qualification invented.


@pytest.mark.skipif(not os.getenv('SMART_WARDROBE_E16B_PRIVATE_FIXTURE'),reason='Protected real response remains outside Git')
def test_real_retained_source_stays_unknown_and_no_mask_is_invented():
    path=Path(os.environ['SMART_WARDROBE_E16B_PRIVATE_FIXTURE'])
    before=path.read_bytes();record=json.loads(before)
    # Private fixture lives under E16B; its original result location is in that
    # stage's immutable baseline metadata. Read the image there without copying it.
    stage=path.parent.parent
    original=Path(json.loads((stage/'BEFORE.json').read_text(encoding='utf-8'))['retained_original_result'])
    plan=candidate.prepare(record,(original.parent.parent/'image.png').read_bytes())
    assert plan['execution']['authorized'] is False and not plan['cpu_colour_support']['available']
    assert record['data']['observation']['normalization']['changes']==[]
    assert all(g[field]['state']=='unknown' for g in record['data']['proposals']['garments'] for field in ('colours','pattern','style'))
    assert before==path.read_bytes()
