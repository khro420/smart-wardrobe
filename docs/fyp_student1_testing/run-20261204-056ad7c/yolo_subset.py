"""Run a reproducible small GPU validation sample in an isolated copy."""
import hashlib, json, random, shutil, time
from pathlib import Path
import torch
from ultralytics import YOLO

root=Path(__file__).resolve().parents[3]
run=Path(__file__).resolve().parent
src=root/'backend/datasets/deepfashion2_yolo_seg'
work=run/'runtime/yolo-subset'
images=sorted((src/'images/validation').glob('*.jpg'))
selected=random.Random(20261204).sample(images, min(64,len(images)))
for image in selected:
    for folder in ('images/val','labels/val'): (work/folder).mkdir(parents=True,exist_ok=True)
    shutil.copy2(image,work/'images/val'/image.name)
    shutil.copy2(src/'labels/validation'/f'{image.stem}.txt',work/'labels/val'/f'{image.stem}.txt')
names=['short_sleeve_top','long_sleeve_top','short_sleeve_outwear','long_sleeve_outwear','vest','sling','shorts','trousers','skirt','short_sleeve_dress','long_sleeve_dress','vest_dress','sling_dress']
yaml=work/'subset.yaml'
yaml.write_text('path: '+work.as_posix()+'\ntrain: images/val\nval: images/val\nnames:\n'+''.join(f'  {i}: {n}\n' for i,n in enumerate(names)),encoding='utf-8')
out=run/'raw/yolo_subset.json'
manifest={'status':'in_progress','sample_seed':20261204,'sample_count':len(selected),'sample_ids':[p.name for p in selected]}
out.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
model=YOLO(str(root/'backend/models/cv/best.pt'))
torch.cuda.reset_peak_memory_stats()
start=time.perf_counter()
m=model.val(data=str(yaml),split='val',imgsz=640,batch=4,device=0,workers=0,plots=False,project=str(work/'runs'),name='validation',exist_ok=False,verbose=False)
manifest.update({'status':'complete','kind':'fresh real model; fixed random subset, not full validation','elapsed_seconds':time.perf_counter()-start,'checkpoint_sha256':hashlib.sha256((root/'backend/models/cv/best.pt').read_bytes()).hexdigest(),'box':{'precision':float(m.box.mp),'recall':float(m.box.mr),'map50':float(m.box.map50),'map50_95':float(m.box.map)},'mask':{'precision':float(m.seg.mp),'recall':float(m.seg.mr),'map50':float(m.seg.map50),'map50_95':float(m.seg.map)},'speed_ms':m.speed,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'class_ids_evaluated':[int(i) for i in m.box.ap_class_index]})
out.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(out)
