"""No paid operations. Real browser inference, downloads, error handling and layout."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image
from preview import ROOT, website, sync_playwright, open_app


def capture(page, name, out):
    page.screenshot(path=out/f"{name}.png", full_page=True)


def test_flow(browser, url, out):
    out.mkdir(parents=True, exist_ok=True)
    page, issues = open_app(browser,url,1400,900)
    calls = []
    page.context.on("request",lambda request: calls.append((request.method,request.url[:240])) if request.url.startswith('http') else None)
    browser_errors = []
    page.on("pageerror", lambda e: browser_errors.append(str(e)))
    initial = page.evaluate("() => [art.subject.elapsed,art.subject.risk,art.subject.eligible,window.CHECK_MODEL.name]")
    assert initial[0] == 0 and initial[2], initial
    for width in [320,360,390,428,660,768,812,900,901,1024,1180,1280,1366,1440,1680]:
        page.set_viewport_size({"width":width,"height":844 if width<1200 else 940})
        dims = page.evaluate("""() => [document.body.scrollWidth, innerWidth,
                    document.querySelector('#board').offsetWidth,document.querySelector('main').offsetWidth,
                    document.querySelector('#paper').offsetWidth]""")
        assert dims[0] <= width+1, (width,dims)
        if width<=900:
            assert .99 <= dims[2]/dims[3] <= 1.01, (width,dims)
            assert .72 <= dims[4]/dims[2] <= .92, (width,dims)
        if width in [320,390,901,1440]:
            capture(page,'width-'+str(width),out)
    page.set_viewport_size({"width":1400,"height":900})
    for name, place in [('pippin','penang'),('bean','highlands')]:
        page.click(f'[data-pet="{name}"]')
        page.wait_for_function(f"() => sample==='{name}' && !changing")
        page.click(f'[data-place="{place}"]')
        page.wait_for_function(f"() => art.place==='{place}'")
        capture(page,name,out)
    page.set_input_files('#uploadInput',{"name":"broken.png","mimeType":"image/png","buffer":b"not a png"})
    page.locator('#photoError:not([hidden])').wait_for()
    assert page.locator('#give').is_enabled()
    page.set_input_files('#uploadInput',{"name":"rejected.txt","mimeType":"text/plain","buffer":b"hello"})
    assert "15 MB" in page.locator('#photoError').inner_text()
    page.set_input_files('#uploadInput',ROOT/'submission/fresh-photo.webp')
    page.wait_for_function("() => sample===null && !changing", timeout=90000)
    fresh = page.evaluate("""() => ({computed:!!art.subject.elapsed,time:art.subject.elapsed,
        risk:art.subject.risk,eligible:art.subject.eligible,features:art.subject.features})""")
    print("New photo",url[:12],fresh["computed"],fresh.get("time"),fresh.get("risk"),"errors",str(issues)[:350],flush=True)
    assert fresh["computed"] and fresh["eligible"] and fresh["risk"] is not None
    page.fill('#petName','Suki')
    page.click('[data-place="penang"]')
    page.wait_for_function("()=>art.place==='penang'")
    capture(page,'upload',out)
    page.click('#adjustBtn')
    page.click('#photoMode')
    capture(page,'framed',out)
    page.click('#maskMode')
    page.fill('#zoom','115')
    page.click('#editMask')
    page.click('#eraseBrush')
    page.click('#brushView',position={"x":100,"y":120})
    assert page.locator('#undoBrush').is_enabled()
    page.click('#undoBrush')
    page.click('#editMask')
    page.click('#apply')
    assert page.evaluate("art.view.scale") == 1.15
    page.click('#adjustBtn')
    page.click('#resetPosition')
    page.keyboard.press('Escape')
    assert page.evaluate("art.view.scale") == 1.15
    page.click('#message summary')
    page.fill('#recipient','Mum')
    page.fill('#note','I finally made it to Penang. You were right about the sunshine!')
    page.wait_for_function("()=>side==='back'")
    capture(page,'note',out)
    page.fill('#recipient','小朋友')
    page.fill('#note','希望你每天都被温柔以待。'*12)
    capture(page,'unicode',out)
    page.fill('#recipient','Mum')
    page.fill('#note','I finally made it to Penang. You were right about the sunshine!')
    page.click('#doneNote')
    page.click('#give')
    page.locator('input[name="fund"][value="vet"]').check()
    page.locator('.choices label').last.click()
    for amount in ['-1','0','4.99','501','15.001','']:
        page.fill('#customAmount',amount)
        assert not page.locator('#confirm').is_enabled(),amount
    page.fill('#customAmount','8.50')
    assert page.inner_text('#net')=='RM 7.24'
    page.locator('.choices label').nth(1).click()
    assert page.inner_text('#fee')=='RM 1.45' and page.inner_text('#net')=='RM 13.55'
    capture(page,'contribution',out)
    page.click('#confirm')
    page.wait_for_selector('#finish:not([hidden])')
    assert 'Vet visits' in page.inner_text('#finishedGift')
    capture(page,'success',out)
    for face in ['Front','Back']:
        with page.expect_download() as saved:
            page.click('#download'+face)
        target = out/('Suki-'+face+'.png')
        saved.value.save_as(target)
        with Image.open(target) as img:
            assert img.size == (1800,1200) and img.format=='PNG'
            assert not img.getexif()
    page.click('#keep')
    page.wait_for_function("() => document.querySelector('#savedCount').textContent==='1'")
    page.reload()
    page.wait_for_selector("#give:enabled")
    page.click('.saved')
    page.locator('.saved-row img').wait_for()
    page.click('.remove')
    page.click('.remove')
    page.wait_for_selector('.saved-row',state='detached')
    page.keyboard.press('Escape')
    page.click('[data-open="model"]')
    assert '3,669' in page.inner_text('#evidence')
    assert 'RM 271.00' in page.inner_text('#forecast')
    page.fill('#gifts','0')
    page.fill('#hosting','10')
    assert 'RM -10.00' in page.inner_text('#forecast')
    page.keyboard.press('Escape')
    for link in ['about','guide','impact']:
        page.locator(f'[data-open="{link}"]').first.click()
        assert page.locator('#info').is_visible()
        page.keyboard.press('Escape')
    assert all(method=='GET' and urlparse(address).netloc==urlparse(url).netloc for method,address in calls),calls
    assert not browser_errors and not issues,issues
    stats = dict(sample=initial,fresh=fresh,requests=[urlparse(addr).path for _,addr in calls])
    (out/'browser-check.json').write_text(json.dumps(stats,indent=2),encoding="utf-8")
    page.close()
    print("PASS",out.name,"network requests (same origin, GET only)",len(calls), flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'.cache'/'flows')
    parser.add_argument('--mode',choices=['static','offline','both'],default='both')
    opts=parser.parse_args()
    with website() as url,sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        if opts.mode!='offline':
            test_flow(browser,url,opts.output/'static')
        if opts.mode!='static':
            test_flow(browser,(ROOT/'dist/Pawpost.html').as_uri(),opts.output/'offline')
