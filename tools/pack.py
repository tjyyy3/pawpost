"""Build a static site archive and an offline, double-clickable HTML edition."""
import base64
import html
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
OUT = ROOT / "dist"


def encode(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


def build():
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT/"pawpost-pages.zip","w",compression=zipfile.ZIP_DEFLATED,compresslevel=8) as bundle:
        for path in sorted(WEB.rglob("*")):
            if path.is_file():
                bundle.write(path,path.relative_to(WEB))
    source = (WEB / "index.html").read_text(encoding="utf-8")
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    for file in (WEB / "assets/fonts").glob("*.woff2"):
        css = css.replace(file.relative_to(WEB).as_posix(),"data:font/woff2;base64,"+encode(file))
    source = source.replace('<link rel="stylesheet" href="styles.css">',"<style>"+css+"</style>")
    source = source.replace('="pawpost.svg"','="data:image/svg+xml;base64,'+encode(WEB/"pawpost.svg")+'"')
    images = {p.stem:"data:image/webp;base64,"+encode(p) for p in (WEB/"assets/pictures").glob("*.webp")}
    thumbs = {p.stem:"data:image/webp;base64,"+encode(p) for p in (WEB/"assets/thumbs").glob("*.webp")}
    source = re.sub(r'src="assets/pictures/([a-z]+)\.webp"',lambda m:'src="'+images[m[1]]+'"',source)
    runtime = WEB/"assets/runtime"
    # A classic worker needs the runtime in its own scope. Its module and
    # binary are also embedded, so the downloaded file makes zero requests.
    ort = (runtime/"ort.wasm.min.js").read_text(encoding="utf-8")
    segment = (WEB/"segment.js").read_text(encoding="utf-8")
    worker_text = ort+"\n"+segment
    fine_worker = ort+"\n"+(WEB/"fine.js").read_text(encoding="utf-8")
    script = """
window.localPictures=__IMAGES__
window.localThumbs=__THUMBS__
window.localEngine=(()=>{
  function read(base64){
    if (Uint8Array.fromBase64) return Uint8Array.fromBase64(base64)
    const n=base64.length*3/4-(base64.endsWith('==')?2:base64.endsWith('=')?1:0)
    const buffer=new Uint8Array(n)
    for(let j=0;j<base64.length;j+=65536){
      const bytes=atob(base64.slice(j,j+65536))
      for(let k=0;k<bytes.length;k++) buffer[3*j/4+k]=bytes.charCodeAt(k)
    }
    return buffer
  }
  const workerURL=URL.createObjectURL(new Blob([__WORKER__],{type:'text/javascript'}))
  const fineURL=URL.createObjectURL(new Blob([__DETAIL_WORKER__],{type:'text/javascript'}))
  return {workerURL,fineURL,detail:()=>read(document.getElementById('detail-data').textContent),files:()=>({
    model:read("__MODEL__"),
    module:read("__MODULE__"),
    wasm:read("__WASM__")
  })}
})()
"""
    for key,value in {
        "__IMAGES__":json.dumps(images),
        "__THUMBS__":json.dumps(thumbs),
        "__WORKER__":json.dumps(worker_text).replace("</","<\\/"),
        "__DETAIL_WORKER__":json.dumps(fine_worker).replace("</","<\\/"),
        "__MODEL__":encode(WEB/"assets/u2netp.onnx"),
        "__MODULE__":encode(runtime/"ort-wasm-simd-threaded.mjs"),
        "__WASM__":encode(runtime/"ort-wasm-simd-threaded.wasm"),
    }.items():
        script = script.replace(key,value)
    def inline(match):
        return "<script>\n"+(WEB/match[1]).read_text(encoding="utf-8")+"\n</script>"
    source = re.sub(r'<script src="([^"]+)"></script>',inline,source)
    source = source.replace("<body>", "<body>\n<script>"+script+"</script>")
    notices = [html.escape(file.read_text(encoding="utf-8",errors="replace")) for file in sorted((WEB/"assets/licenses").glob("*.txt"))]
    detail = '<script type="application/octet-stream" id="detail-data">'+encode(WEB/"assets/fur.onnx")+'</script>'
    source = source.replace("</body>", '<div hidden id="third-party-licenses">'+"\n\n".join(notices)+"</div>\n"+detail+"</body>")
    (OUT/"Pawpost.html").write_text(source,encoding="utf-8")
    for name in ["Pawpost.html","pawpost-pages.zip"]:
        print(name,(OUT/name).stat().st_size,"bytes")


if __name__ == "__main__":
    build()
