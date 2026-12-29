"""Regenerate competition screenshots from the running studio and verify the demo drive."""
from pathlib import Path
import sys
import cv2
import numpy as np
from preview import ROOT, website, sync_playwright, open_app


def gallery(browser, url, out):
    out.mkdir(exist_ok=True,parents=True)
    page, issues = open_app(browser,url)

    def shot(name):
        page.mouse.move(0,0)
        page.evaluate('document.activeElement?.blur();window.scrollTo(0,0)')
        page.screenshot(path=out/f'{name}.png',full_page=True,animations='disabled')

    shot('studio')
    page.click('#message summary')
    page.fill('#recipient','Mum')
    page.fill('#note','I found the best spot on the beach and saved you a seat. Wish you were here!')
    page.wait_for_function("side==='back'")
    shot('message')
    page.click('#doneNote')
    page.click('#give')
    page.locator('input[name="fund"][value="vet"]').check()
    assert page.inner_text('#net')=='RM 13.55'
    shot('gift')
    page.click('#driveLink')
    page.wait_for_selector('#downloadInvite:enabled')
    link=page.input_value('#publicLink')
    assert link=='https://tjyyy3.github.io/pawpost/?id=CARE-01&fund=vet&place=penang&qty=6&unit=4500',link
    assert page.inner_text('#budgetTarget')=='RM 270.00'
    shot('rescue-kit')
    with page.expect_download() as payload:
        page.click('#downloadInvite')
    invitation=out/'invitation.png'
    payload.value.save_as(invitation)
    data=cv2.imdecode(np.frombuffer(invitation.read_bytes(),np.uint8),cv2.IMREAD_GRAYSCALE)
    target,_,_=cv2.QRCodeDetector().detectAndDecode(data)
    assert target==link,target
    page.click('#report summary')
    page.click('#fillLedger')
    assert page.input_value('#ledger').strip()==(ROOT/'submission/sample-drive.csv').read_text().strip()
    assert page.inner_text('#ledgerNet')=='RM 40.50'
    assert page.inner_text('#ledgerGap')=='RM 229.50'
    shot('settlement')
    print('Drive link, QR, example file and net proceeds verified.',flush=True)
    page.goto(url)
    page.wait_for_selector('#give:enabled')
    page.set_input_files('#uploadInput',ROOT/'web/assets/pictures/milo.webp')
    page.wait_for_function('!changing && !sample && art.subject.elapsed>0')
    page.fill('#petName','Milo')
    def front():
        return page.evaluate("document.querySelector('#postcard').toDataURL()")
    quick=front()
    page.click('#enhance')
    page.wait_for_function('!refining && art.subject.fine',timeout=180000)
    fine=front()
    assert quick!=fine
    assert page.evaluate('art.subject.elapsed>0')
    page.click('#enhance')
    assert front()==quick
    page.click('#enhance')
    assert front()==fine
    assert not [x for x in issues if 'willReadFrequently' not in x],issues
    # A contact sheet, with one fixed viewport over each unmodified 1800 x 1200 canvas.
    page.set_viewport_size({'width':1600,'height':900})
    page.evaluate("""async ([first,second])=>{
      document.body.innerHTML=`<article id="evidence">
      <header><b><img src="pawpost.svg" alt=""> Pawpost</b><span>Langkawi &nbsp; / &nbsp; Milo</span></header>
      <h1>Look at the fur against the sky.</h1>
      <div class="pair">
        <section><h2>Quick</h2><div><img src="${first}"></div></section>
        <section><h2>Fine fur</h2><div><img src="${second}"></div></section>
      </div>
      <footer>Same upload and destination. Both portraits were processed in the browser.</footer></article>`
      await Promise.all(Array.from(document.images).map(img=>img.decode()))
    }""",[quick,fine])
    page.add_style_tag(content="""
    body{margin:0;background:#faf8ee}
    #evidence{width:1600px;height:900px;padding:42px 60px 34px;color:#19324b;background:#faf8ee}
    #evidence header,#evidence header b,#evidence .pair{display:flex;align-items:center;justify-content:space-between}
    #evidence header{padding:0;background:none;border:none;height:56px;font-size:24px;font-weight:600}
    #evidence header b{gap:12px;font:800 38px var(--serif);letter-spacing:-1.1px}
    #evidence header img{width:56px}
    #evidence h1{font:760 67px var(--serif);margin:22px 0 21px;letter-spacing:-2.2px}
    #evidence h2{font:700 31px "DM Sans";margin:0 0 11px;color:#8e3b27;letter-spacing:-.5px}
    #evidence section+section h2{color:#056957}
    #evidence section>div{position:relative;width:724px;height:506px;overflow:hidden}
    #evidence section img{max-width:none;width:1800px;height:1200px;position:absolute;left:-897px;top:-88px}
    #evidence footer{display:block;background:none;border:0;padding:0;margin:22px 0 0;
        font:500 24px "DM Sans";color:#3d5362;text-align:left}
    """)
    page.evaluate('document.fonts.ready')
    page.screenshot(path=out/'fur-comparison.png',animations='disabled')
    print('Verified both models on one upload, switching between results and screenshots.',flush=True)
    page.close()


if __name__=='__main__':
    output=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'.cache'/'gallery'
    with website() as base,sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        gallery(browser,base,output)
