"""Read-only dataset and checkpoint inventory; writes only alongside this script."""
import collections
import hashlib
import json
import os
import platform
import shutil
import sys
from pathlib import Path
from importlib import metadata

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'backend' / 'datasets'
OUT = Path(__file__).resolve().parent / 'raw' / 'inventory.json'
result = {'status':'in_progress','python': sys.version, 'platform': platform.platform(), 'cpu_identifier': os.environ.get('PROCESSOR_IDENTIFIER'), 'disk_bytes': shutil.disk_usage(ROOT)._asdict(), 'packages': {}, 'datasets': {}, 'checkpoints': {}}
def save(): OUT.write_text(json.dumps(result, indent=2), encoding='utf-8')
save()
for name in ('torch', 'torchvision', 'ultralytics', 'transformers', 'pytest', 'fastapi'):
    try: result['packages'][name] = metadata.version(name)
    except metadata.PackageNotFoundError: result['packages'][name] = None
for relative in ('deepfashion2/train/image', 'deepfashion2/train/annos', 'deepfashion2/validation/image', 'deepfashion2/validation/annos', 'deepfashion2_yolo_seg/images/train', 'deepfashion2_yolo_seg/images/validation', 'deepfashion2_yolo_seg/labels/train', 'deepfashion2_yolo_seg/labels/validation', 'fashionpedia/train', 'fashionpedia/test', 'vitonhd/paired_test', 'DressCode/upper_body', 'DressCode/lower_body', 'DressCode/dresses'):
    p = DATA / relative
    if p.exists():
        files = [f for f in p.iterdir() if f.is_file()]
        result['datasets'][relative] = {'direct_files': len(files), 'suffix_counts': dict(collections.Counter(x.suffix.lower() for x in files)), 'subdirectories': [x.name for x in p.iterdir() if x.is_dir()]}
    else: result['datasets'][relative] = None
    save()
for split in ('train', 'validation'):
    d = DATA / 'deepfashion2_yolo_seg' / 'labels' / split
    if not d.exists(): continue
    counts = collections.Counter(); empty = 0; malformed = 0
    checked = 0
    for file in d.glob('*.txt'):
        if checked >= 5000: break
        checked += 1
        lines = file.read_text(encoding='utf-8').splitlines()
        if not any(line.strip() for line in lines): empty += 1
        for line in lines:
            if not line.strip(): continue
            try:
                vals = [float(v) for v in line.split()]
                if len(vals) < 7 or len(vals) % 2 != 1 or vals[0] != int(vals[0]) or not 0 <= vals[0] < 13 or any(not 0 <= v <= 1 for v in vals[1:]): malformed += 1
                else: counts[int(vals[0])] += 1
            except (ValueError, OverflowError): malformed += 1
    result['datasets']['yolo_label_summary_' + split] = {'sample_method':'first 5000 directory entries; not representative or full audit', 'files_checked':checked, 'instances_by_zero_based_class': dict(sorted(counts.items())), 'instances_valid': sum(counts.values()), 'empty_files': empty, 'malformed_lines': malformed}
    save()
for rel in ('backend/models/cv/best.pt', 'backend/models/cv/last.pt', 'backend/models/cv/yolov8s-seg.pt', 'backend/runs/fashionpedia_attribute_heads/step2000.pt', 'backend/runs/catvton_dresscode_attention/step1000/attention_experiment.pt'):
    p = ROOT / rel
    if not p.exists(): result['checkpoints'][rel] = None; continue
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''): h.update(chunk)
    result['checkpoints'][rel] = {'bytes': p.stat().st_size, 'sha256': h.hexdigest()}
    save()
result['status']='complete_bounded_inventory'
save()
print(OUT)
