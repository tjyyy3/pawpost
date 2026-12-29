# Pawpost — A postcard from your pet, a gift for a rescue

[Make a postcard](https://tjyyy3.github.io/pawpost/) · [Try a shelter invitation](https://tjyyy3.github.io/pawpost/?id=CARE-01&fund=vet&place=penang&qty=6&unit=4500) · [Source](https://github.com/tjyyy3/pawpost) · [Notebook source](https://github.com/tjyyy3/pawpost/blob/main/submission/Pawpost.ipynb)

## A reason to give

Milo has never been to Langkawi. His owner can still send Mum a postcard from the beach, complete with his portrait, a handwritten-style message and a tiny stamp of his face.

Pet owners are the prospective donors. A rescue can send its supporters a link to a specific need, such as six vet visits. In return for a small gift, an owner gets a personalized digital souvenir to keep or share with family. The owner previews the actual result before choosing an amount. We offer a starting gift of RM 5 and show the estimated fees and proceeds. The proposed pilot would test whether that exchange earns more for a rescue than a direct appeal.

**The prototype collects no money.** All causes, gifts, reports and payment confirmations are simulated. The example animals and scenery are AI-generated. This is an independent competition project.

## Try both sides of the drive

1. Upload an unfamiliar JPG, PNG or WebP, or use [Suki](https://raw.githubusercontent.com/tjyyy3/pawpost/main/submission/fresh-photo.webp), a fourth photo outside the presets. Choose Penang and compare Quick with **Refine fur**. Suki's cushion is an example of a background mistake that passes the first quality check.
2. Adjust the portrait, paint out a stray patch or keep the entire photo in a frame. Flip the card, write a note and simulate a gift. Download the two 1800 × 1200 PNGs. Sharing offers only the front, keeping the message out of the share sheet.
3. Open **Rescue kit**. Six checkups at RM 45 set a target of RM 270. A volunteer can download an invitation with a QR code. Its URL contains only public drive settings. Try the donor view. RM 47.42 covers one RM 45 checkup after our example fee.
4. In **Check settled gifts**, load the example for CARE-01. Two unique settled gifts leave RM 41.65. A refunded gift costs another RM 1.15 in retained fees. The report shows RM 40.50 net and RM 229.50 remaining. It excludes pending, duplicate and off-drive gifts, and flags conflicts for review.

A CSV cannot authenticate a payment. In a live pilot a verified rescue would own a hosted checkout and receive funds directly. An approved server record would determine the beneficiary and campaign terms. We would verify signed processor events, reconcile each payment ID once, account for refunds and disputes, and rate-limit checkout creation. Clicks, shares, editable links and local files would never trigger a payout.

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

## One month with 1,000 active users

At [3% plus RM 1 per domestic card payment](https://stripe.com/en-my/payments/pricing), a RM 15 gift leaves RM 13.55. Assuming 20 gifts, gross proceeds are RM 300 and fees RM 29, leaving **RM 271**. Five gifts leave RM 67.75. With 20 gifts, two full refunds, retained fees and an illustrative RM 50 hosting bill, RM 191 remains before taxes, labour and other costs. At zero gifts that same bill creates a RM 50 loss.

The demo costs RM 0 for server inference and RM 0 for static hosting within free limits. Devices supply compute and data. Estimate 3 MB per cold start, another 15.9 MB for a first upload and 92.1 MB for optional Fine fur. With 500 uploads and 100 Fine users that is about 20 GB. If everyone downloads both models, about 111 GB exceeds the [100 GB monthly soft limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). GitHub Pages hosts only this simulation. A live pilot needs suitable hosting and payment infrastructure.

The next test would randomly assign consenting visitors to the same rescue appeal with or without the postcard. Compare 30-day net settled MYR per assigned visitor after fees, refunds and hosting. Track completion on slower devices, correction rates and complaints alongside revenue.
