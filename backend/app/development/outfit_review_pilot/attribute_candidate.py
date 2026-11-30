"""E16C CPU preparation only: one inactive observation prompt/schema candidate.

No runner, route, worker launch, model load or pilot-record writes. The future
authorized experiment reuses the unchanged Qwen/Guard execution path. Preparing
this task is not GPU permission or evidence of better image recognition.
"""
from copy import deepcopy
from hashlib import sha256
import json

from app.application.outfit_review import observation_v11 as visual, output_handling
from app.application.outfit_review.contract import ModelRun, digest
from app.application.outfit_review.images import prepare_image
from app.application.outfit_review.model import DEFAULT_CANDIDATE
from .quick_feedback import digest as json_digest
from .analysis import partial_proposals

VERSION = 'offline-attribute-observation-e16c-0.1.0'
PROMPT_VERSION = 'visible-attribute-attention-e16c-0.1.0'
ATTRIBUTE_GUIDANCE = """
For each visible garment, inspect its colours, pattern and appearance style
separately rather than letting uncertainty about its category decide every field.
Record clearly supported garment hues, including smaller visible colour accents,
in the existing colours array. This is an unordered palette: list order does not
establish primary/secondary importance, measured coverage or colour dominance.
Do not copy skin, hair, nearby layers or background colours into a garment.
Check the surface for visible print/graphics or another supported pattern; not
noticing a mark does not by itself establish plain. Keep ambiguous detail uncertain
or Unknown. Do not identify text, logos or brands from an indistinct marking.
Emit style explicitly for every item. It remains a subjective appearance proposal,
not a measurement or a fact inferred from category, sporting use or occasion.
Use Unknown if it is not visually supportable. Never invent a style to fill a field.
Unknown with empty values and genuine uncertain alternatives are valid outcomes.
Do not omit visible garments to avoid uncertain attributes. These instructions do
not resolve person selection, garment identity, layering or invisible footwear.
"""
SYSTEM_PROMPT = visual.SYSTEM_PROMPT + ATTRIBUTE_GUIDANCE


def decoding_schema():
    schema = deepcopy(output_handling.decoding_schema())
    item = schema['$defs']['Item']
    if 'style' not in item['required']:
        item['required'].append('style')  # Explicit Unknown is still allowed.
    return schema


def prepare(record, png):
    """Bind an offline task to the exact saved source and original full image.

    No expected labels, masks, source category guesses or user goals enter model
    messages. A rectangular region is metadata, never foreground evidence.
    """
    if record.get('sha256') != json_digest(record.get('data')):
        raise ValueError('Retained result integrity differs')
    source = record['data']
    if source.get('state') != 'completed':
        raise ValueError('A complete retained baseline observation is required')
    obs = visual.parse_observation(json.dumps(source['observation']))
    if digest(obs) != source['observation_sha256'] or obs.run.model != DEFAULT_CANDIDATE:
        raise ValueError('Baseline observation or candidate identity differs')
    if not partial_proposals(obs)['usable']:
        raise ValueError('Baseline person/physical garment scope is unresolved')
    binding = source['binding']
    if (obs.image.original_sha256, obs.image.oriented_pixels_sha256) != (binding['original_sha256'], binding['pixels_sha256']):
        raise ValueError('Baseline source binding differs')
    if sha256(png).hexdigest() != binding['stored_png_sha256']:
        raise ValueError('Stored image bytes differ')
    image, _ = prepare_image(png)
    if (image.oriented_pixels_sha256, image.width, image.height) != (obs.image.oriented_pixels_sha256, obs.image.width, obs.image.height):
        raise ValueError('Image pixels, orientation or dimensions differ')
    import base64
    messages = [{'role':'system','content':SYSTEM_PROMPT}, {'role':'user','content':[
        {'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(png).decode()}},
        {'type':'text','text':visual.USER_PROMPT}]}]
    schema = decoding_schema()
    plan = dict(version=VERSION, prompt_version=PROMPT_VERSION,
        source=dict(result_sha256=json_digest(source), observation_sha256=digest(obs), binding=deepcopy(binding)),
        image=obs.image.model_dump(mode='json'), baseline_run=obs.run.model_dump(mode='json'),
        task=dict(name='offline_attribute_observation_e16c', schema=schema, messages=messages),
        prompt_sha256=sha256(json.dumps(messages,sort_keys=True).encode()).hexdigest(), schema_sha256=json_digest(schema),
        original_png_sha256=sha256(png).hexdigest(), image_transform='unchanged_oriented_full_image_no_crop_no_mask',
        cpu_colour_support=dict(available=False,state='unknown',reason='No reliable source-bound garment masks in this observation; rectangles are not masks'),
        colour_order='unordered_no_primary_secondary_authority',
        execution=dict(authorized=False,maximum_calls=1,automatic_retries=False,production_entrypoint=False,
            guard='unchanged QwenObserverNormalized.guarded / QwenObserver._run / Guard / OwnedJob',
            gpu_layers=32,cpu_projector=True,context=6144,image_min_tokens=1024,image_max_tokens=1024,
            max_output_tokens=2000,cache_ram=0,parallel=1,
            sampling=dict(temperature=.7,top_p=.8,top_k=20,presence_penalty=1.5,repeat_penalty=1,min_p=0,seed=42,cache_prompt=False),
            preload_ram_gib=8,runtime_ram_gib=2,free_vram_mib=512,
            required=['fresh_separate_approval','games_closed','fresh_resource_admission','quiet_gpu','zero_student1_jobs','exclusive_owned_worker','fresh_asset_hash_verification']),
        publication='withheld_research_only_not_user_confirmed')
    plan['plan_sha256'] = json_digest(plan)
    return plan


def parse_candidate(plan, raw, run: ModelRun):
    """CPU-only adapter for a future raw response. No merging or publication."""
    if plan.get('plan_sha256') != json_digest({k:v for k,v in plan.items() if k!='plan_sha256'}):
        raise ValueError('Frozen experiment content differs')
    if plan['version'] != VERSION or plan['schema_sha256'] != json_digest(plan['task']['schema']):
        raise ValueError('Candidate profile differs')
    if plan['task']['schema'] != decoding_schema() or plan['task']['messages'][0] != {'role':'system','content':SYSTEM_PROMPT}:
        raise ValueError('Candidate prompt/schema changed')
    prompt = sha256(json.dumps(plan['task']['messages'],sort_keys=True).encode()).hexdigest()
    if prompt != plan['prompt_sha256'] or run.prompt_sha256 != prompt:
        raise ValueError('Candidate run does not bind the prepared prompt')
    if run.run_id == plan['baseline_run']['run_id']:
        raise ValueError('Do not reuse the historical run identity for a candidate response')
    for field in ('model','revision','weights_sha256','projector_sha256','runtime','runtime_build','runtime_executable_sha256'):
        if getattr(run,field) != plan['baseline_run'][field]:
            raise ValueError('Model/projector/runtime differs from the frozen baseline')
    image = visual.old.ImageIdentity.model_validate_json(json.dumps(plan['image']))
    observation = output_handling.observe(image, run, raw)
    # The legacy reader supplies a default. This candidate independently requires
    # an explicit response, including Unknown, so omission cannot appear improved.
    if any('style' not in item for item in json.loads(raw)['items']):
        raise ValueError('Candidate must explicitly report style, including Unknown')
    return dict(version=VERSION,source=deepcopy(plan['source']),observation=observation.model_dump(mode='json'),
        publication='withheld_research_only_not_user_confirmed',scores=None,production_activation=False,
        colour_order='unordered_no_primary_secondary_authority')
