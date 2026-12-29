"""Measure actual Pawpost alpha on a fixed sample of each breed.
Only summary rows leave the local benchmark folder. The server is loopback.
"""
import argparse
import base64
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import tarfile
import time

import cv2
import numpy as np
from PIL import Image
from preview import ROOT, website, sync_playwright, open_app

sys.path.insert(0, str(ROOT / "research"))
from extract import annotations, rgb_input, session

COMPARE = """async ({photoB64, maskB64}) => {
  const img=new Image()
  img.src='data:image/jpeg;base64,'+photoB64
  await img.decode()
  const photo=Portrait.prepare(img)
  const mask=new Float32Array(Uint8Array.from(atob(maskB64),c=>c.charCodeAt(0)).buffer)
  const start=performance.now()
  const alpha=refineMatte(photo,mask)
  const elapsed=performance.now()-start
  const pixels=alpha.getContext('2d').getImageData(0,0,alpha.width,alpha.height).data
  const values=new Uint8Array(pixels.length/4)
  for(let j=0;j<values.length;j++)values[j]=pixels[4*j+3]
  let raw=''
  for(let j=0;j<values.length;j+=8192)raw+=String.fromCharCode(...values.subarray(j,j+8192))
  return [btoa(raw), alpha.width, alpha.height, elapsed]
}"""


def encoded(payload):
    return base64.b64encode(payload).decode("ascii")


def measure(alpha, labels, band):
    fg, bg = labels == 1, labels == 2
    pred = alpha >= .5
    coverage = np.count_nonzero(fg & pred)/max(1,fg.sum()+np.count_nonzero(bg & pred))
    fg_edge = band & fg
    bg_edge = band & bg
    leak = alpha[bg_edge].mean() if bg_edge.any() else np.nan
    lost = (1-alpha[fg_edge]).mean() if fg_edge.any() else np.nan
    return dict(iou=coverage, spill=leak, loss=lost, balanced=(leak+lost)*.5)


def run(data, out, split, per_breed, provider):
    metadata, maps = annotations(data/"annotations.tar.gz")
    runner = session(provider,2)
    # Hash order does not depend on image content, score or animal difficulty.
    selected = set()
    for breed in range(1,38):
        eligible = [k for k,v in metadata.items() if v[:2]==[split,breed]]
        selected.update(sorted(eligible,key=lambda k:sha256(("pawpost-edge-v1:"+k).encode()).digest())[:per_breed])
    rows = []
    start = time.perf_counter()
    with website() as url,sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        page,issues = open_app(browser,url)
        with tarfile.open(data/"images.tar.gz","r|gz",bufsize=1024*1024) as archive:
            for item in archive:
                key = Path(item.name).stem
                if key not in selected:
                    continue
                binary = archive.extractfile(item).read()
                with Image.open(BytesIO(binary)) as im:
                    rgb = rgb_input(im)
                    saved = BytesIO()
                    # Re-encode only when browser orientation would differ from the trimap.
                    if im.getexif().get(274,1)!=1:
                        im.convert("RGB").save(saved,format="JPEG",quality=98)
                        binary=saved.getvalue()
                prob=runner.run(["1959"],{"input.1":rgb})[0][0,0]
                alpha_b64,width,height,ms=page.evaluate(COMPARE,dict(photoB64=encoded(binary),maskB64=encoded(prob.tobytes())))
                refined = np.frombuffer(base64.b64decode(alpha_b64),dtype=np.uint8).reshape(height,width)/255
                smooth = np.clip((prob-.18)/.64,0,1)
                raw = cv2.resize(smooth*smooth*(3-2*smooth),(width,height),interpolation=cv2.INTER_LINEAR)
                with Image.open(BytesIO(maps[key])) as trimap:
                    labels=np.array(trimap.resize((width,height),Image.Resampling.NEAREST))
                distance = cv2.distanceTransform((labels!=3).astype("uint8"),cv2.DIST_L2,5)
                band = (distance<=max(2,round(.02*min(height,width)))) & (labels!=3)
                row=dict(id=key,breed=metadata[key][1],species=metadata[key][2])
                for name,mask in [("plain",raw),("guided",refined)]:
                    row.update({name+'_'+k:round(float(v),7) for k,v in measure(mask,labels,band).items()})
                rows.append(row)
                if len(rows)%50==0:
                    print(len(rows), "elapsed", round(time.perf_counter()-start,1),"s", flush=True)
                if len(rows)==len(selected):
                    break
        if issues:
            print('Browser messages',issues[:2])
    assert len(rows)==len(selected)
    with out.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for k in row:
        if '_' in k: print(k,round(np.nanmean([r[k] for r in rows]),6))
    print("Missing bands",sum(not np.isfinite(r["guided_balanced"]) for r in rows))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=ROOT/".cache")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--split",choices=["trainval","test"],default="trainval")
    p.add_argument("--per-breed",type=int,default=10)
    p.add_argument("--provider",choices=["CPU","Dml"],default="CPU")
    run(**vars(p.parse_args()))
