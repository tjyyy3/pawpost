"""Cache U²-Net-p outputs only for the three bundled, identified demo photos."""
import base64
import gzip
import json
from pathlib import Path

from preview import ROOT, sync_playwright, website

SAMPLES = ["milo", "pippin", "bean"]
SCRIPT = """async name => {
  const photo = Portrait.prepare(await Card.load(name))
  const {width,height} = photo
  const pixels = Portrait.sample(photo.getContext('2d').getImageData(0,0,width,height))
  const {mask} = await Portrait.infer(pixels)
  const bytes = Uint8Array.from(mask,p=>Math.round(Math.max(0,Math.min(1,p))*255))
  let raw=''
  for (let b of bytes) raw+=String.fromCharCode(b)
  return {...Portrait.measure(mask,width,height), mask:btoa(raw)}
}"""

with website() as url, sync_playwright() as pw, pw.chromium.launch(headless=True) as browser:
    page = browser.new_page()
    page.goto(url)
    page.locator("#give:enabled").wait_for(timeout=60000)
    records = {}
    mattes = {}
    for name in SAMPLES:
        result = page.evaluate(SCRIPT, name)
        zipped = gzip.compress(base64.b64decode(result["mask"]), mtime=0)
        result["mask"] = base64.b64encode(zipped).decode()
        records[name] = result
        detail = page.evaluate("""async name=>{
          const photo=Portrait.prepare(await Card.load(name))
          const result=await Fur.refine(photo,()=>{})
          const bitmap=result.alpha.getContext('2d').getImageData(0,0,512,512).data
          let data=''
          for(let i=3;i<bitmap.length;i+=4) data+=String.fromCharCode(bitmap[i])
          return btoa(data)
        }""",name)
        mattes[name]=base64.b64encode(gzip.compress(base64.b64decode(detail),mtime=0)).decode()
        print(name, len(zipped), "bytes, fine mask",len(mattes[name]), flush=True)
    (ROOT/"web"/"fur-samples.js").write_text("window.PAW_FUR="+json.dumps(mattes,separators=(",",":"))+";\n",encoding="utf-8")
    file = ROOT / "web" / "examples.js"
    file.write_text("window.PAW_EXAMPLES="+json.dumps(records, separators=(",", ":"))+";\n", encoding="utf-8")
