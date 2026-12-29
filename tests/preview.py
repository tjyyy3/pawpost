"""Exercise the app through a clean, disposable Chromium test profile."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Static(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def website(handler=Static):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(handler, directory=str(ROOT / "web"))) as http:
        loop = Thread(target=http.serve_forever, daemon=True)
        loop.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/"
        finally:
            http.shutdown()
            loop.join()


def open_app(browser, url, width=1440, height=940):
    page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
    page.set_default_timeout(50000)
    issues = []
    page.on("pageerror", lambda e: issues.append(str(e)))
    page.on("console", lambda msg: issues.append(msg.text) if msg.type in ("error", "warning") else None)
    page.on("response", lambda r: issues.append(f"{r.status} {r.url[:140]}") if r.status >= 400 else None)
    page.goto(url)
    try:
        page.locator("#give:enabled").wait_for(timeout=70000)
        page.evaluate("document.fonts.ready")
    except Exception:
        print(issues[:6], page.locator("#photoError").text_content(), flush=True)
        raise
    return page, issues


def capture(output, offline=False):
    output.mkdir(parents=True, exist_ok=True)
    with website() as url, sync_playwright() as pw, pw.chromium.launch(headless=True) as browser:
        if offline:
            url = (ROOT / "dist/Pawpost.html").as_uri()
        page, issues = open_app(browser, url)
        result = page.evaluate("() => ({eligibility:art.subject.eligible, elapsed:art.subject.elapsed, features:art.subject.features})")
        print(json.dumps(result, ensure_ascii=True), flush=True)
        for name, w, h in [("laptop",1366,768),("wide",1536,960),("phone",390,844),("tablet",812,1080)]:
            page.set_viewport_size({"width":w,"height":h})
            page.screenshot(path=output/(name+".png"), full_page=True)
        page.set_viewport_size({"width":1366,"height":820})
        page.click("#flipBtn")
        page.screenshot(path=output/"reverse.png",full_page=True)
        page.click("#flipBtn")
        page.click("#give")
        page.screenshot(path=output/"give.png",full_page=True)
        page.click("#confirm")
        page.locator("#finish:not([hidden])").wait_for()
        page.screenshot(path=output/"complete.png",full_page=True)
        print("issues",issues[:8],flush=True)
        assert result['eligibility'] and not issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT/".cache"/"previews")
    parser.add_argument("--offline",action="store_true")
    args = parser.parse_args()
    capture(args.output,args.offline)
