"""Check a shelter's budget, shared invitation, ledger and donor flow."""
import argparse
import base64
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

import cv2
import numpy as np

from preview import ROOT, sync_playwright, website, open_app

def test(page,output,base):
    page.click('#driveLink')
    page.fill('#driveID','CITY-26')
    page.fill('#quantity','8')
    page.fill('#unitCost','45.00')
    assert page.inner_text('#budgetTarget')=='RM 360.00'
    page.click('#report summary')
    page.click('#fillLedger')
    assert page.inner_text('#ledgerNet')=='RM 40.50'
    assert page.inner_text('#ledgerGap')=='RM 319.50'
    page.screenshot(path=output/'report.png',full_page=True)
    before=page.input_value('#publicLink')
    link=urlsplit(before)
    assert link.hostname=='tjyyy3.github.io' and link.path=='/pawpost/'
    assert parse_qs(link.query)=={'id':['CITY-26'],'place':['penang'],'unit':['4500'],'qty':['8'],'fund':['vet']}
    incoming=page.input_value('#ledger')
    page.fill('#ledger',incoming+'\nCITY-26,P1002,settled,100,2')
    assert 'Conflicting' in page.inner_text('#reportError')
    assert page.locator('#reportResult').is_hidden()
    page.fill('#ledger','Bad Header')
    assert page.locator('#reportError').is_visible()
    page.fill('#ledger',incoming)
    assert page.input_value('#publicLink')==before
    page.fill('#driveID',' ')
    assert page.locator('#driveError').is_visible()
    page.fill('#driveID','CITY-26')
    page.click('#report summary')
    page.set_viewport_size({'width':1440,'height':940})
    page.wait_for_selector('#downloadInvite:enabled')
    page.screenshot(path=output/'kit.png',full_page=True)
    with page.expect_download() as payload:
        page.click('#downloadInvite')
    invitation=output/'invitation.png'
    payload.value.save_as(invitation)
    image=cv2.imdecode(np.frombuffer(invitation.read_bytes(),np.uint8),cv2.IMREAD_GRAYSCALE)
    assert tuple(image.shape)==(1440,1200)
    text,_,_=cv2.QRCodeDetector().detectAndDecode(image)
    print('QR',text, flush=True)
    assert text==before
    page.set_viewport_size({'width':360,'height':804})
    assert page.evaluate("document.body.scrollWidth")<=360
    page.screenshot(path=output/'kit-mobile.png',full_page=True)
    page.click('#tryLink')
    assert page.is_visible('#driveBanner')
    page.set_viewport_size({'width':1440,'height':920})
    page.goto(base+'?'+link.query)
    page.wait_for_selector('#give:enabled')
    assert page.is_visible('#driveBanner')
    assert 'CITY-26' in page.inner_text('#inviteHeading')
    page.click('#give')
    page.click('#unitGift')
    assert page.inner_text('#net')=='RM 45.00'
    assert page.inner_text('#payLabel')=='Simulate RM 47.42 gift'
    page.screenshot(path=output/'unit-gift.png',full_page=True)
    page.locator('[value="meals"][type="radio"]').check()
    assert page.is_hidden('#unitGift')
    page.locator('[value="vet"][type="radio"]').check()
    page.click('#confirm')
    page.wait_for_selector('#finish:not([hidden])')
    assert 'RM 45.00' in page.inner_text('#finishedGift')
    print('Drive, CSV, fees and link tests passed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=ROOT/'.cache'/'drive')
    p.add_argument('--offline',action='store_true')
    args=p.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    with website() as url,sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        if args.offline:
            url=(ROOT/'dist/Pawpost.html').as_uri()
        page,issues=open_app(browser,url)
        try: test(page,args.output,url)
        finally:print('Browser',issues[:4],flush=True)
        assert not issues
