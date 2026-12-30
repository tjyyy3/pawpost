# Pawpost — A postcard from your pet, a gift for a rescue

[Make a postcard](https://tjyyy3.github.io/pawpost/) · [Try a shelter invitation](https://tjyyy3.github.io/pawpost/?id=CARE-01&fund=vet&place=penang&qty=6&unit=4500) · [Source](https://github.com/tjyyy3/pawpost) · [Notebook source](https://github.com/tjyyy3/pawpost/blob/main/submission/Pawpost.ipynb)

## Why give when a screenshot is free?

Milo has never been to Kuala Lumpur. His owner can still send Mum a birthday card from the Twin Towers, with a note from Milo and his own portrait on the stamp.

The sender is the prospective donor. Anyone can save a clean **1200 × 800 front for free**. A simulated gift from RM 5 adds the front and the private message side at 1800 × 1200, a 1080 × 1920 phone wallpaper and a 1080 × 1080 cut-edge stamp. Every amount gets the same set. Preview all four, download them separately or take a ZIP. For a private chat, save both sides as a single greeting. The value we want to test is whether a useful personal gift makes a rescue appeal worth acting on.

**No real money changes hands.** Animals and scenery are generated illustrations or sample photos. All causes, prices, transactions and proposed payouts are examples. This independent competition demo has no sponsor or shelter affiliation.

## Try it as an owner and a volunteer

1. Upload [Suki](https://raw.githubusercontent.com/tjyyy3/pawpost/main/submission/fresh-photo.webp) or an unfamiliar photo. The studio shows a frame immediately. Keep it on a slow connection, or let the local model finish. Suki’s cushion is a background mistake that escapes the first quality check. Paint it out or compare Fine fur.
2. Choose one of six Malaysian scenes. Switch from a travel card to a birthday or adoption greeting. Your own text survives a change of occasion. The same mask supplies every preview.
3. Download the free front and choose a separate rescue invitation. Its QR leads back to the studio with public campaign settings. The recipient, message and uploaded image stay out of the URL. The image you explicitly download or share still contains your pet.
4. Open **Rescue kit**. Six vet checkups at RM 45 make a RM 270 target. A RM 15 gift leaves RM 13.55, about 30% of one checkup. Choosing a full checkup proposes RM 47.42 including the illustrative fee.
5. Load the CARE-01 sample in **Check settled gifts**. Two unique settled gifts leave RM 41.65. Retaining a refunded gift’s fee costs RM 1.15. The report shows RM 40.50 net and RM 229.50 still needed. Pending, duplicate and off-drive rows add no credit. Conflicting amounts stop the calculation.

The invitation links exclusively to this demonstration. In a live pilot a verified rescue would receive money through its own hosted checkout. An approved server record would set beneficiary and terms. We would rate-limit checkout creation, verify signed payment events and reconcile once per payment ID, including disputes and refunds. Local CSV files, QR parameters, clicks and shares cannot establish receipt or authorize a transfer.

## What the model changes

A hard outline left a dark ridge around Milo's ear against a yellow sky. A more precise silhouette helps, but semi-transparent fur still carries the old background colour. We addressed both problems.

Quick uses [U²-Net-p](https://github.com/xuebinqin/U-2-Net) and a colour-guided edge pass. For Fine fur we converted [BiRefNet Lite Matting](https://huggingface.co/ZhengPeng7/BiRefNet_lite-matting) to a fixed 512-pixel ONNX graph. We expressed deformable sampling with standard GridSample operations so the graph can run in browser WebAssembly. A local adaptation of [PyMatting's multilevel estimator](https://github.com/pymatting/pymatting) recovers foreground colour before compositing. The three samples reuse cached predictions. Fresh uploads run locally. Photos, notes and payment rows stay on the device.

We trained a separate quality check for each mode. Its 18 inputs describe mask shape, confidence and location. It predicts the risk of foreground intersection over union (IoU) below 0.80, an engineering threshold. The studio can recommend review while leaving the owner in control.

## Evidence and misses

The attached notebook runs offline on frozen measurements for all 7,349 listed [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/) images. It fits and exports the browser checks. [Image-to-table scripts](https://github.com/tjyyy3/pawpost/tree/main/research) reproduce those measurements separately. We compared logistic regression with shallow boosting by five-fold breed-grouped validation on 3,680 development images. Logistic regression won on Brier score for both modes. We then evaluated 3,669 held-out images.

| Test result | Quick | Fine fur |
| --- | ---: | ---: |
| Mean IoU on labelled pixels | 87.1% | 94.2% |
| Mean IoU counting uncertain borders as background | 69.0% | 75.4% |
| Images below 0.80 labelled IoU | 833 | 309 |
| Brier score, constant prior → fitted risk | 0.176 → 0.124 | 0.078 → 0.057 |
| Poor outlines flagged / all warnings | 362 / 494 | 183 / 487 |

A fixed ellipse scored 50.4% labelled IoU. The paired gain from Quick to Fine was 7.16 percentage points (95% breed-clustered bootstrap interval 5.86–8.62). Fine moved 631 poor outlines above the threshold but pushed 107 the other way, so switching back matters. Quick missed 471 poor outlines. A low risk score can still conceal an obvious local error.

On a paired 370-image test subset, balanced edge error averaged 6.96% for plain Quick, 6.91% after guidance and 4.67% for Fine. Fine lost less foreground while retaining more background. Its lower average comes from larger gains on a subset. It reduced this error on 169 of 370 photos. The annotations cannot measure exact translucent hair colour. These tests measure pet separation. They provide no evidence of willingness to pay.

## When is the large model worth waiting for?

The studio shows a warning when an outline needs review. Fine fur is always optional on a successful new cutout. We replayed the existing rule after seeing aggregate results, with no new threshold fitting. Assume all 494 warned owners request Fine, with the original estimate retained for five unusable Fine results. This yields 91.33% mean IoU versus 88.08% for a random policy at the same request rate. The warning policy rescues 305 poor outlines and creates 13 new ones. Average incremental model data per cold upload falls to 12.4 MB from 92.1 MB for universal refinement. This is a policy simulation. Actual choices remain unmeasured.

## One month with 1,000 active users

At [3% plus RM 1 per domestic card payment](https://stripe.com/en-my/payments/pricing), twenty gifts of RM 15 would raise RM 300 gross. Fees of RM 29 leave **RM 271**. The 2% assumption has no observed conversion data. At RM 5, fees take 23%, and it takes 71 gifts to match the same monthly net. A RM 30 option needs 10. We keep RM 15 as an editable example. With twenty RM 15 gifts, two full refunds, retained fees and an illustrative RM 50 hosting bill, RM 191 remains before taxes, labour and other expenses. With zero gifts that bill creates a RM 50 loss.

Within free limits the demo costs RM 0 for hosting and RM 0 for server inference. Devices supply compute and data. The initial screen uses about 1.7 MB, including six small thumbnails. Full-size destinations load on selection. For 1,000 cold starts, one additional scene each, 500 new uploads (about 16 MB each) and 100 Fine requests, decoded assets total about 19.3 GB. HTTP compression and repeat visits affect actual traffic. If everyone tries every backdrop and both models the decoded total approaches 112 GB, enough to risk the [100 GB monthly soft limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). GitHub Pages only hosts the simulation. A live pilot needs appropriate hosting and payment infrastructure.

The next test would randomly assign consenting visitors to the same rescue appeal with or without the postcard offer. Compare 30-day settled MYR per assigned visitor after fees, refunds and hosting. Include everyone who only saves a free card. Track slow-device completion, corrections, refunds and complaints alongside revenue.
