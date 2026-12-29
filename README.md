# Pawpost

[Open the postcard studio](https://tjyyy3.github.io/pawpost/) · [Try a rescue drive](https://tjyyy3.github.io/pawpost/?id=CARE-01&fund=vet&place=penang&qty=6&unit=4500) · [Run the notebook](submission/Pawpost.ipynb) · [Reproduce the results](research/README.md)

[Watch the 2:44 walkthrough](https://raw.githubusercontent.com/tjyyy3/pawpost/main/submission/Pawpost-demo.mp4) · [Read the writeup](submission/WRITEUP.md) · [See the screenshots and captions](submission/README.md)

A pet owner makes a two-sided travel postcard for someone they love. A shelter sets a costed goal and shares an illustrated invitation. Pawpost connects those two actions in a browser-only prototype for [PetFinder.my AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good).

**All funds and transfers are fictional.** This demo requests no payment details, takes no money, and makes no claim of real donations. No affiliation with a shelter or payment provider is implied.

![Pawpost postcard studio with a golden retriever in Langkawi](submission/studio.png)

## Try it in two minutes

1. Choose a sample or download [Suki's new test photo](submission/fresh-photo.webp) and upload it. Try your own JPG, PNG or WebP too.
2. Compare the quick cutout with **Refine fur**. The optional 92 MB model runs on your device. Adjust the crop, erase a stray patch, restore fur or keep the original in a frame.
3. Choose Penang, write a note, flip the card, select a cause, and simulate a gift. Save either side as an 1800 × 1200 PNG. Only the front is offered for sharing.
4. Open **Rescue kit**. The example asks for six checkups at RM 45 each. Download and scan the invitation. **Try as donor** calculates a one-checkup gift of RM 47.42, leaving RM 45 after the example fee.
5. Open **Check settled gifts**, load the sample, or import [the example CSV](submission/sample-drive.csv) with drive ID CARE-01. It includes a duplicate, a pending payment, a refund and an off-drive event. Net after fees is RM 40.50. The remaining need is RM 229.50. A CSV is not proof of receipt.

## Evidence

![The same upload of Milo against a yellow sky. Fine fur reduces the dark fringe over both ears.](submission/fur-comparison.png)

Both views use a new upload of the same photograph, the same destination and the same crop. To reproduce this comparison, upload [Milo](web/assets/pictures/milo.webp) and select **Refine fur**. The sample buttons already use precomputed Fine fur results.

On all 3,669 images in the Oxford-IIIT Pet test split, mean foreground IoU measured on labelled pixels was 50.4% for a fixed ellipse, 87.1% for Quick and 94.2% for Fine fur. On the same grid, 631 poor masks crossed the 80% mark in the positive direction and 107 in the opposite direction. The user can switch back. Trimap ambiguity, pet-versus-background mistakes and unmeasured donor preferences remain important limitations.

![Mean overlap and calibration of the two checks](research/quality.png)

[Quick results](research/results.json) · [Fine results](research/detail-results.json) · [Data and methods](research/README.md)

## What stays local

Your picture, name, note and any CSV rows stay on the device. Presets use cached model outputs. A fresh upload fetches same-origin program assets and weights, never a paid inference endpoint. A saved card stores just the completed images and the chosen destination and cause in this browser. The invitation encodes a public ID, budget, cause and destination. No payment event or private message travels in it. There is no analytics backend.

## Run the site

Use a recent browser with WebAssembly SIMD. In the repository root run the command below and open [the local studio](http://127.0.0.1:8077/).

```sh
python -m http.server 8077 --bind 127.0.0.1 --directory web
```

No build, API key, external asset host or account is required. For an offline file, run `python tools/pack.py` and open `dist/Pawpost.html`. This version contains both inference engines, so it is large. Online, the larger model is lazy-loaded only on request. Local storage and native sharing vary by browser.

## Cost and pilot

At 1,000 visitors, assuming 20 gifts of RM 15, domestic card fees of [3% + RM 1](https://stripe.com/en-my/pricing) leave RM 271 before taxes, labour, refunds and other costs. This is a scenario. No conversion rate was measured. Static demo hosting and server inference are modelled at RM 0 within free limits. The notebook tests alternative gift sizes and a paid-hosting downside.

GitHub Pages is for this no-payment demonstration. A live pilot would need an appropriate host, an authorized rescue's hosted checkout, authenticated settlement events, server-side reconciliation, and explicit consent for campaign claims. The public invitation and local records must never authorize payment or establish progress.

## Validation

Use a project environment with Python 3.12, the dependencies in `requirements.txt`, a Playwright Chromium build and a current Node.js. Run the checks from the repository root.

```sh
python tools/pack.py
node --test tests/ledger.test.js
python tests/flows.py
python tests/fine.py
python tests/recovery.py
python tests/drive.py
python tests/drive.py --offline
python tests/gallery.py
```

The browser tests exercise uploads, both model paths, corrections, local storage, exports, scannable invitations, fee rounding and error states. [Code license](LICENSE) · [Notices and asset provenance](NOTICE.md)
