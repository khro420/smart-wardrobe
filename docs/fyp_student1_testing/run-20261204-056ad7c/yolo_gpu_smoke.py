"""Bounded GPU smoke on three validation images; not a model accuracy benchmark."""
import hashlib
import json
import time
from pathlib import Path

import torch
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / 'raw' / 'yolo_gpu_smoke.json'
images = sorted((ROOT / 'backend/datasets/deepfashion2_yolo_seg/images/validation').glob('*.jpg'))[:3]
weights = ROOT / 'backend/models/cv/best.pt'
if not torch.cuda.is_available() or len(images) != 3:
    raise RuntimeError('CUDA or three validation images unavailable')
model = YOLO(str(weights))
torch.cuda.reset_peak_memory_stats()
rows = []
for image in images:
    started = time.perf_counter()
    prediction = model.predict(str(image), device=0, conf=0.25, retina_masks=True, verbose=False, save=False)[0]
    torch.cuda.synchronize()
    rows.append({'image_name': image.name, 'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(), 'detections': len(prediction.boxes), 'has_masks': prediction.masks is not None, 'classes': [int(v) for v in prediction.boxes.cls.cpu().tolist()], 'wall_seconds_including_first_call_setup': time.perf_counter()-started, 'model_speed_ms': prediction.speed})
    OUT.write_text(json.dumps({'status':'in_progress','rows':rows}, indent=2), encoding='utf-8')
OUT.write_text(json.dumps({'status':'complete', 'kind':'fresh real-model execution; three non-random validation images; no accuracy labels', 'device':torch.cuda.get_device_name(0), 'weights_sha256':hashlib.sha256(weights.read_bytes()).hexdigest(), 'peak_allocated_bytes':torch.cuda.max_memory_allocated(), 'rows':rows}, indent=2), encoding='utf-8')
print(OUT)
