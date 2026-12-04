"""Plot historical recorded YOLO run values, not new model measurements."""
import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[3]
out=Path(__file__).resolve().parent/'figures'
out.mkdir(exist_ok=True)
with (root/'backend/runs/train-8/results.csv').open(newline='',encoding='utf-8') as f:
    rows=list(csv.DictReader(f))
epochs=[int(r['epoch']) for r in rows]
for filename,title,keys in [('training_loss.png','Recorded training losses',('train/box_loss','train/seg_loss','train/cls_loss')),('validation_loss.png','Recorded validation losses',('val/box_loss','val/seg_loss','val/cls_loss')),('validation_metrics.png','Recorded validation mask metrics',('metrics/precision(M)','metrics/recall(M)','metrics/mAP50(M)','metrics/mAP50-95(M)'))]:
    fig,ax=plt.subplots(figsize=(9,5),layout='constrained')
    for key in keys: ax.plot(epochs,[float(r[key]) for r in rows],label=key)
    ax.set(title=title+' — historical train-8',xlabel='Epoch',ylabel='Recorded value')
    ax.grid(alpha=.25);ax.legend();fig.savefig(out/filename,dpi=180);plt.close(fig)
metrics=json.loads((root/'backend/runs/held_out_segmentation/metrics/results.json').read_text(encoding='utf-8'))['metrics']['per_category']
fig,ax=plt.subplots(figsize=(10,6),layout='constrained')
names=list(metrics);ax.barh(names,[metrics[n]['mask_map50'] for n in names]);ax.invert_yaxis();ax.set(xlim=(0,1),xlabel='Mask mAP@0.5',title='Historical DeepFashion2 validation by category');ax.grid(axis='x',alpha=.25);fig.savefig(out/'historical_class_map50.png',dpi=180);plt.close(fig)
print(out)
