"""Score the deployed fine-fur model on the same 10 images per test breed as the browser audit.

The alpha comparison uses bilinear resizing to camera resolution. It does not
measure human judgement, RGB foreground recovery, or an exact unknown trimap.
"""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import tarfile
import time

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

from extract import annotations, features, scores, ROOT

sys.path.insert(0, str(ROOT / 'tests'))
from edges import measure


def evaluate(data, dest, provider, full=False):
    meta, trimaps = annotations(data / 'annotations.tar.gz')
    selected=set()
    for breed in range(1,38):
        group=[k for k,v in meta.items() if v[:2]==['test',breed]]
        selected.update(sorted(group,key=lambda k:sha256(('pawpost-edge-v1:'+k).encode()).digest())[:10])
    if full:
        selected=set(meta)
    seen=set()
    if dest.exists():
        with dest.open(newline='',encoding='utf-8') as csvfile:
            seen.update(row['id'] for row in csv.DictReader(csvfile))
    assert seen <= selected
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=5
    opts.inter_op_num_threads=1
    opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    opts.enable_mem_pattern=False
    runner=ort.InferenceSession(str(ROOT/'web/assets/fur.onnx'),opts,providers=[provider+'ExecutionProvider'])
    print('Evaluating',len(selected),'images via',runner.get_providers(),flush=True)
    start=time.perf_counter()
    with tarfile.open(data/'images.tar.gz',mode='r|gz',bufsize=1024*1024) as tg, dest.open('a',encoding='utf-8',newline='') as f:
        writer=None
        for member in tg:
            key=Path(member.name).stem
            if not member.name.endswith(".jpg") or key not in selected or key in seen:
                continue
            with Image.open(BytesIO(tg.extractfile(member).read())) as photo:
                w,h=photo.size
                pix=np.asarray(photo.convert('RGB').resize((512,512),Image.Resampling.BILINEAR))
            inputs=((pix/255.-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1).astype('float32')[None]
            pred=runner.run(['alpha'],{'pixels': inputs})[0].squeeze()
            assert pred.shape==(512,512) and np.isfinite(pred).all()
            # The application stores alpha on an eight-bit canvas before compositing.
            values=np.round(np.clip(pred,0,1)*255).astype('uint8')
            alpha=cv2.resize(values,(w,h),interpolation=cv2.INTER_LINEAR)/255
            with Image.open(BytesIO(trimaps[key])) as trimap:
                labels=np.asarray(trimap.resize((w,h),Image.Resampling.NEAREST))
            distance=cv2.distanceTransform((labels!=3).astype('uint8'),cv2.DIST_L2,5)
            band=(distance<=max(2,round(.02*min(h,w)))) & (labels!=3)
            row={'id':key}
            row.update({'detail_'+k:round(float(v),7) for k,v in measure(alpha,labels,band).items()})
            if full:
                grid=cv2.resize(pred,(320,320),interpolation=cv2.INTER_LINEAR)
                grid_labels=np.asarray(Image.fromarray(labels).resize((320,320),Image.Resampling.NEAREST))
                row.update({k:float(f"{v:.8g}") for k,v in features(grid,w,h).items()})
                row.update({k:float(f"{v:.8g}") for k,v in scores(grid,grid_labels).items()})
            if writer is None:
                writer=csv.DictWriter(f,fieldnames=row)
                if not seen:
                    writer.writeheader()
            writer.writerow(row)
            f.flush()
            seen.add(key)
            if len(seen)%(250 if full else 20)==0 or len(seen)<4: print(len(seen),round(time.perf_counter()-start,2),'s',flush=True)
    assert seen==selected
    print('Complete',len(seen),flush=True)


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--data',type=Path,default=ROOT/'.cache')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--provider',choices=['CPU','Dml'],default='CPU')
    p.add_argument('--full',action='store_true')
    options=p.parse_args()
    evaluate(options.data,options.out,options.provider,options.full)
