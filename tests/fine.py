"""Check cache parity and both model paths. Use a photo outside the sample list."""
import argparse
import json
import time
import numpy as np
from pathlib import Path

from preview import ROOT, sync_playwright, website, open_app


def detail(page):
    page.click('#enhance')
    page.wait_for_function("()=>!refining", timeout=180000)
    result=page.evaluate("""() => ({
        fine:!!art.subject.fine, score:art.subject.risk, ms:art.subject.elapsed,
        features:art.subject.features, label:document.getElementById('fineHelp').innerText
    })""")
    print("Fine",result['fine'],"ms",result.get('ms'),"risk",result.get('score'),flush=True)
    assert result['fine'],page.locator('#toast').text_content()
    return result


def check(browser,url,out):
    out.mkdir(parents=True,exist_ok=True)
    page,issues=open_app(browser,url,1440,940)
    calls=[]
    page.context.on("request",lambda req:calls.append((req.method,req.url[:180])) if req.url.startswith('http') else None)
    assert page.evaluate('art.subject.fine && art.subject.elapsed===0')
    page.screenshot(path=out/'hero.png',full_page=True)
    assert not page.evaluate("()=>performance.getEntriesByType('resource').some(x=>x.name.endsWith('.onnx'))")
    page.set_input_files('#uploadInput',ROOT/'submission/fresh-photo.webp')
    page.wait_for_function("()=>!changing && !sample",timeout=60000)
    assert page.evaluate("art.subject.eligible && art.subject.elapsed>0")
    page.screenshot(path=out/'quick.png',full_page=True)
    page.click('#enhance')
    page.click('#enhance')
    page.wait_for_function('()=>!refining')
    assert not page.evaluate("Boolean(art.subject.fine)")
    report=detail(page)
    page.mouse.move(0,0)
    page.screenshot(path=out/'fine.png',full_page=True)
    page.click('#enhance')
    assert not page.evaluate("Boolean(art.subject.fine)")
    page.click('#enhance')
    assert page.evaluate("art.subject.fine")
    page.click('#adjustBtn')
    page.click('#apply')
    assert page.evaluate("art.subject.fine")
    page.click('#give')
    assert page.locator('#fineControls').is_hidden()
    page.click('#editCard')
    page.set_input_files('#uploadInput',ROOT/'web/assets/pictures/milo.webp')
    page.wait_for_function("()=>!changing && !sample")
    second=detail(page)
    assert second['ms']>0
    page.screenshot(path=out/'upload-milo.png',full_page=True)
    # Mask bytes must match the precomputed sample to within backend rounding.
    mae=page.evaluate("""async () => {
      const current=art.subject.alpha
      const sample=await Fur.sample(art.subject.photo,'milo')
      const a=current.getContext('2d').getImageData(0,0,512,512).data
      const b=sample.alpha.getContext('2d').getImageData(0,0,512,512).data
      let error=0
      for(let i=3;i<a.length;i+=4)error+=Math.abs(a[i]-b[i])
      return error/(512*512*255)
    }""")
    print('Sample alpha MAE',mae,'browser issues',issues[:3],flush=True)
    assert mae<.001
    assert not [err for err in issues if 'willReadFrequently' not in err],issues
    assert not calls if url.startswith('file:') else all(m=='GET' and u.startswith(url) for m,u in calls)
    (out/'fine-report.json').write_text(json.dumps({'suki':report,'milo':second,'cache_mae':mae,'requests':calls},indent=2),encoding='utf-8')
    page.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['static','offline','both'],default='both')
    parser.add_argument('--output',type=Path,default=ROOT/'.cache'/'fur')
    params=parser.parse_args()
    with website() as url,sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        if params.mode!='offline':check(browser,url,params.output/'static')
        if params.mode!='static':check(browser,(ROOT/'dist/Pawpost.html').as_uri(),params.output/'offline')
