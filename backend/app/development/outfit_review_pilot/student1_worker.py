"""Owned child only. No CV/model imports before the parent's guarded permit."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

WEIGHTS_SHA = '2d162cc52e69e526e715a883ab67dcabba7470a29cc6d9af51558eeaf8de49c0'


def source_hashes():
    backend=Path(__file__).resolve().parents[3]
    paths=[*sorted((backend/'app/infrastructure/ai/cv').rglob('*.py')),
        backend/'app/infrastructure/ai/attribute_embedding_adapter.py',
        backend/'app/infrastructure/config.py',
        backend/'app/domain/value_objects/garment_attributes.py',
        backend/'app/application/outfit_review/device_provenance.py',Path(__file__).resolve()]
    return {str(path.relative_to(backend)).replace('\\','/'):sha256(path.read_bytes()).hexdigest() for path in paths}


def main(folder):
    folder = Path(folder).resolve(strict=True)
    def stage(name):
        import os
        with (folder/'execution-stage.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(dict(stage=name,time=time.time(),pid=os.getpid(),parent_pid=os.getppid()))+'\n')
    stage('awaiting_parent_permit')
    request = json.loads((folder/'request.json').read_text())
    if sys.stdin.readline().strip() != request['permit']:
        raise ValueError('Missing owned-parent permit')
    stage('parent_permit_received')
    if source_hashes()!=request['source_files']:
        raise ValueError('Extraction source changed before loading')
    model = Path(__file__).resolve().parents[3]/'models/cv/best.pt'
    if sha256(model.read_bytes()).hexdigest() != WEIGHTS_SHA or request['binding']['model_sha256'] != WEIGHTS_SHA:
        raise ValueError('Segmentation weights changed')
    image = folder/'input.png'
    if sha256(image.read_bytes()).hexdigest() != request['binding']['stored_png_sha256']:
        raise ValueError('Input image changed')
    # Existing Student 1 code, imported only under parent resource protection.
    stage('importing_student1_dependencies')
    started = time.perf_counter()
    import torch
    import cv2
    import ultralytics
    from app.infrastructure.ai.cv.pipeline import GarmentPipeline
    from app.infrastructure.ai.attribute_embedding_adapter import get_attribute_adapter
    stage('loading_segmentation_model')
    pipeline = GarmentPipeline(str(model))
    loaded = time.perf_counter()
    stage('student1_pipeline_started')
    output = pipeline.process(str(image), save_dir=None, include_media=True)
    stage('student1_pipeline_returned')
    ended = time.perf_counter()
    if source_hashes()!=request['source_files']:
        raise ValueError('Extraction source changed during execution')
    if 'error' in output or len(output.get('results', [])) > 24:
        raise ValueError('Extraction failed or exceeded the bounded inventory')
    total = 0
    stage('optional_attribute_adapter')
    attributes = get_attribute_adapter()
    for index, row in enumerate(output['results']):
        # Same original crop input and optional adapter used by wardrobe
        # processing. It respects current config, local assets and its original
        # unavailable-result behavior. No VTOFF or wardrobe writer is invoked.
        crop_path=folder/f'{index}-attributes.png'
        crop_path.write_bytes(row['crop_png'])
        row['optional_attributes']=attributes.extract(str(crop_path)).values
        crop_path.unlink()
        for kind in ('mask_png','crop_png'):
            payload = row.pop(kind)
            total += len(payload)
            if len(payload) > 20*1024**2 or total > 64*1024**2:
                raise ValueError('Extraction media exceeds private output bounds')
            (folder/f'{index}-{kind}.png').write_bytes(payload)
            row[kind+'_sha256'] = sha256(payload).hexdigest()
    from app.application.outfit_review.device_provenance import describe
    capture = dict(binding=request['binding'],output=output,provenance=dict(
        source='Student 1 GarmentPipeline.process + get_attribute_adapter.extract',device=str(pipeline.detector.model.device),
        device_provenance=describe(pipeline.detector.model),
        integration_version='student1-complete-transfer-e18-0.1.0',device_policy='student1_as_configured',
        weights_sha256=WEIGHTS_SHA,torch=torch.__version__,ultralytics=ultralytics.__version__,opencv=cv2.__version__,python=sys.version,
        source_files=request['source_files'],
        load_seconds=loaded-started,inference_seconds=ended-loaded,run_id=request['run_id'],
        person_identity='not_detected_requires_user_review',canonical_size=512,source_space_masks=True))
    raw = json.dumps(capture,allow_nan=False).encode()
    if len(raw) > 1024**2:
        raise ValueError('Oversized extraction record')
    (folder/'capture.pending').write_bytes(raw)
    (folder/'capture.pending').replace(folder/'capture.json')
    stage('capture_saved')
    # Keep the interpreter/job proof live until independent parent validation
    # and monitoring shutdown. EOF or a different acknowledgement is a failure.
    if sys.stdin.readline().strip()!=request['permit']+'-result-accepted':
        raise ValueError('Missing owned-parent result acknowledgement')
    stage('result_acknowledged')


if __name__ == '__main__':
    main(sys.argv[1])
