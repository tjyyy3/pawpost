"""Local browser test of interrupted cutout downloads on a phone-sized viewport."""
import gzip
from threading import Event

from preview import ROOT, Static, sync_playwright, open_app, website


class TestHost(Static):
    quick = 0
    fine = 0
    resume = Event()
    resume_quick = Event()

    def do_GET(self):
        if self.path == '/assets/u2netp.onnx':
            TestHost.quick += 1
            if TestHost.quick == 1:
                return self.send_error(503)
            if TestHost.quick == 2:
                self.send_response(200)
                self.send_header('Content-Encoding', 'gzip')
                self.end_headers()
                with (ROOT / 'web/assets/u2netp.onnx').open('rb') as weights:
                    self.wfile.write(gzip.compress(weights.read(1024 * 1024), compresslevel=1))
                self.wfile.flush()
                TestHost.resume_quick.wait(30)
                return
        if self.path == '/assets/fur.onnx':
            TestHost.fine += 1
            path = ROOT / 'web/assets/fur.onnx'
            if TestHost.fine == 1:
                self.send_response(200)
                self.send_header('Content-Encoding', 'gzip')
                self.end_headers()
                with path.open('rb') as weights:
                    self.wfile.write(gzip.compress(weights.read(1024 * 1024), compresslevel=1))
                self.wfile.flush()
                TestHost.resume.wait(25)
                return
            if TestHost.fine == 2:
                return self.send_error(503)
        return super().do_GET()


def exercise(browser, url):
    page, _ = open_app(browser, url, 390, 844)
    errors = []
    calls = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.context.on('request', lambda req: calls.append((req.method,req.url)) if req.url.startswith('http') else None)
    photo = ROOT / 'submission/fresh-photo.webp'
    page.set_input_files('#uploadInput',photo)
    page.wait_for_function('!changing && !sample')
    assert page.evaluate('!art.useMask && art.subject.unavailable')
    assert page.is_enabled('#give') and page.is_visible('#warning')
    print('Missing Quick model leaves a usable framed photo.',flush=True)
    page.click('#retryQuick')
    page.wait_for_function("changing && !$('quickWait').hidden && $('quickLoad').value>0")
    assert page.is_visible('#frameNow')
    assert page.evaluate('!art.useMask && !sample && art.subject.photo.width>64')
    page.click('#frameNow')
    page.wait_for_function('!changing && !sample')
    TestHost.resume_quick.set()
    assert page.evaluate('art.subject.skipped && !art.useMask')
    assert page.is_enabled('#give') and page.is_enabled('#freeFront')
    assert page.is_hidden('#quickWait')
    with page.expect_download() as free:
        page.click('#freeFront')
    assert free.value.suggested_filename.endswith('free-front.png')
    print('Interrupted Quick can export a frame before retry.',flush=True)
    page.click('#retryQuick')
    page.wait_for_function('!changing && !sample')
    assert page.evaluate('art.subject.eligible && art.subject.elapsed>0')
    page.evaluate('window.startingPortrait=art.subject')
    page.click('#enhance')
    page.wait_for_function("document.querySelector('#busyText').innerText.includes('%')", timeout=18000)
    assert page.inner_text('#busyText').endswith(' 1%')
    assert page.inner_text('#enhance')=='Cancel' and page.is_visible('#busy')
    assert page.evaluate('document.body.scrollWidth<=390')
    page.click('#enhance')
    page.wait_for_function('!refining')
    TestHost.resume.set()
    print('Cancelled during partial download.',flush=True)
    def quick_preserved():
        assert page.evaluate('window.startingPortrait===art.subject')
        assert page.is_enabled('#give') and not page.is_visible('#busy')

    quick_preserved()
    page.click('#enhance')
    page.wait_for_function('!refining')
    assert 'first version' in page.inner_text('#toast')
    quick_preserved()
    print('Both cancellation and an HTTP error preserved the quick result.',flush=True)
    page.click('#enhance')
    page.wait_for_function('!refining', timeout=180000)
    assert page.evaluate('Boolean(art.subject.fine)'), 'Retry did not recover the Fine fur model'
    assert page.is_enabled('#give') and page.evaluate('document.body.scrollWidth<=390')
    page.click('#give')
    page.click('#confirm')
    page.wait_for_selector('#finish:not([hidden])')
    assert not errors and all(m=='GET' and u.startswith(url) for m,u in calls)
    assert (TestHost.quick, TestHost.fine)==(3,3)
    print('Retry succeeded. Reached the simulated gift using same-origin GET requests only.')
    page.close()


if __name__=='__main__':
    with website(TestHost) as url, sync_playwright() as pw, pw.chromium.launch(headless=True) as browser:
        try:
            exercise(browser, url)
        finally:
            TestHost.resume_quick.set()
            TestHost.resume.set()
