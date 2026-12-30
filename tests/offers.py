"""Exercise the free front, private gift and public invitation on the release builds."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import argparse
from io import BytesIO
import json
import zipfile

import cv2
import numpy as np
from PIL import Image

from preview import ROOT, open_app, sync_playwright, website


def check(browser, url, output):
    output.mkdir(parents=True,exist_ok=True)
    pg,issues=open_app(browser,url,1366,820)
    local=url.startswith('file:')
    requests=[]
    pg.context.on('request',lambda req:requests.append((req.method,req.url)) if req.url.startswith('http') else None)

    def shot(name):
        pg.mouse.move(0,0)
        pg.evaluate('document.activeElement?.blur();window.scrollTo(0,0)')
        pg.screenshot(path=output/(name+'.png'),full_page=True,animations='disabled')

    def get_file(selector,name,size=None):
        with pg.expect_download() as d:
            pg.click(selector)
        path=output/name
        d.value.save_as(path)
        if size:
            with Image.open(path) as image:
                assert image.size==size and image.format=='PNG' and not image.getexif()
        return path

    def read_qr(path):
        img=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),cv2.IMREAD_GRAYSCALE)
        decoded,_,_=cv2.QRCodeDetector().detectAndDecode(img)
        assert decoded
        return decoded

    def pick(place):
        pg.click(f'[data-place="{place}"]')
        pg.wait_for_function('id=>!loadingPlace && art.place===id',arg=place)

    places=pg.evaluate('Object.keys(Card.places)')
    assert len(places)==6 and pg.locator('#scene option').count()==6
    assert pg.locator('#occasion option').count()==7
    initial=pg.evaluate("""()=>performance.getEntriesByType('resource').filter(r=>r.name.startsWith('http')).map(r=>new URL(r.name).pathname)""")
    if not local:
        assert not any(f.endswith(('.onnx','.wasm')) for f in initial)
        assert not any('/pictures/'+n+'.webp' in f for n in places[1:] for f in initial)
        weight=sum((ROOT/'web'/f.lstrip('/')).stat().st_size for f in set(initial))+ (ROOT/'web/index.html').stat().st_size
        print('Cold studio, decoded assets:',weight,'bytes',flush=True)
        (output/'startup.json').write_text(json.dumps(dict(bytes=weight,paths=initial)))
    assert pg.is_visible('#firstUse')!=local
    for w,h in [(320,780),(360,800),(390,844),(768,1024),(901,820),(1280,720),(1366,820),(1440,960)]:
        pg.set_viewport_size(dict(width=w,height=h))
        assert pg.evaluate('document.body.scrollWidth')<=w
        if w==390:shot('mobile')
    for place in places:
        pick(place)
    pick('kl')
    pg.select_option('#occasion','birthday')
    assert 'birthday' in pg.input_value('#note').lower()
    shot('birthday')
    pg.click('#message summary')
    pg.fill('#recipient','Mum')
    pg.fill('#note','I saved a seat for you by the lake. Happy birthday!')
    pg.click('#doneNote')
    pg.select_option('#occasion','adoption')
    assert 'by the lake' in pg.input_value('#note')
    pg.select_option('#occasion','birthday')
    pg.wait_for_function("side==='front'")
    before=pg.evaluate("document.querySelector('#postcard').toDataURL()")
    for face in ['phone','stamp','back','front']:
        pg.click(f'[data-side="{face}"]')
        assert pg.evaluate('side')==face
        assert pg.evaluate('()=>{const c=document.querySelector("#postcard");return c.width===Card.sizes[side][0] && c.height===Card.sizes[side][1]}')
    assert pg.evaluate("document.querySelector('#postcard').toDataURL()")==before
    free=get_file('#freeFront','free.png',(1200,800))
    pg.click('#inviteEditor')
    pg.select_option('#inviteCause','vet')
    poster=get_file('#savePoster','invitation.png',(1080,1350))
    link=read_qr(poster)
    assert link==pg.input_value('#shareURL')
    assert link=='https://tjyyy3.github.io/pawpost/?id=DEMO-VET&fund=vet&place=kl&qty=6&unit=4500',link
    pg.keyboard.press('Escape')
    # A new private back must not affect the public image or its link.
    pg.click('#message summary')
    pg.fill('#recipient','A private name')
    pg.fill('#note','PRIVATE BACK')
    pg.click('#doneNote')
    free2=get_file('#freeFront','second-front.png',(1200,800))
    assert free.read_bytes()==free2.read_bytes()
    pg.click('#inviteEditor')
    pg.select_option('#inviteCause','vet')
    poster2=get_file('#savePoster','second-invitation.png',(1080,1350))
    assert poster.read_bytes()==poster2.read_bytes()
    pg.keyboard.press('Escape')
    pg.click('#message summary')
    pg.fill('#recipient','Mum')
    pg.fill('#note','I saved a seat for you by the lake. Happy birthday!')
    pg.click('#doneNote')
    pg.click('#give')
    assert pg.locator('#setPreview button').count()==4
    pg.locator('input[name="fund"][value="vet"]').check()
    assert '30% of one checkup' in pg.inner_text('#giftImpact')
    assert '47.42' in pg.inner_text('#unitGift')
    assert pg.inner_text('#net')=='RM 13.55'
    shot('gift')
    pg.click('#unitGift')
    assert pg.inner_text('#net')=='RM 45.00'
    assert '1 checkup' in pg.inner_text('#giftImpact')
    pg.locator('.choices label').first.click()
    assert pg.inner_text('#net')=='RM 3.85'
    pg.locator('.choices label').nth(1).click()
    pg.click('#confirm')
    pg.wait_for_selector('#finish:not([hidden])')
    shot('ready')
    pack=get_file('#downloadSet','Milo.zip')
    with zipfile.ZipFile(pack) as bundle:
        assert bundle.testzip() is None and len(bundle.namelist())==4
        for key,label,size in [('Front','Front',(1800,1200)),('Back','Back',(1800,1200)),('Phone','Wallpaper',(1080,1920)),('Stamp','Stamp',(1080,1080))]:
            artifact=get_file('#download'+key,key+'.png',size)
            data=bundle.read('Pawpost-kl-'+label+'.png')
            assert data==artifact.read_bytes()
            if key=='Stamp':
                with Image.open(BytesIO(data)) as stamp:
                    assert stamp.getpixel((0,0))[3]==0
    get_file('#saveGreeting','Greeting.png',(1200,1632))
    pg.click('#keep')
    pg.wait_for_function("document.querySelector('#savedCount').textContent==='1'")
    pg.click('.saved')
    with pg.expect_download() as restored:
        pg.get_by_role('button',name='Gift set · ZIP',exact=True).click()
    assert restored.value.path().read_bytes()==pack.read_bytes()
    pg.keyboard.press('Escape')
    # A live QR must keep the exact campaign ID, unit price and target through the free flow.
    pg.goto(url+'?id=RIVER-7&fund=vet&place=sabah&qty=9&unit=4200')
    pg.wait_for_selector('#give:enabled')
    assert pg.evaluate('art.place')=='sabah'
    get_file('#freeFront','campaign-free.png',(1200,800))
    pg.click('#inviteEditor')
    assert pg.locator('#inviteCause').is_disabled()
    direct=get_file('#savePoster','campaign.png',(1080,1350))
    target=urlsplit(read_qr(direct))
    assert target.scheme=='https' and target.hostname=='tjyyy3.github.io' and target.path=='/pawpost/'
    assert parse_qs(target.query)=={'id':['RIVER-7'],'fund':['vet'],'place':['sabah'],'qty':['9'],'unit':['4200']}
    pg.keyboard.press('Escape')
    pg.click('#driveLink')
    for place in ['melaka','kl','sabah']:
        pg.select_option('#scene',place)
        pg.wait_for_selector('#downloadInvite:enabled')
        file=get_file('#downloadInvite','drive-'+place+'.png',(1200,1440))
        assert read_qr(file)==pg.input_value('#publicLink')
    assert not issues,issues[:4]
    assert not requests if local else all(m=='GET' and u.startswith(url) for m,u in requests)
    print(output.name,'Free, gift set, saved set, private greeting, 5 QR checks and privacy passed.',flush=True)
    pg.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['static','offline','both'],default='both')
    parser.add_argument('--output',type=Path,default=ROOT/'.cache'/'offers')
    args=parser.parse_args()
    with website() as base,sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        if args.mode!='offline':check(browser,base,args.output/'static')
        if args.mode!='static':check(browser,(ROOT/'dist/Pawpost.html').as_uri(),args.output/'offline')
