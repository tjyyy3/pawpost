# Pawpost competition materials

[Studio](https://tjyyy3.github.io/pawpost/) · [Example checkup drive](https://tjyyy3.github.io/pawpost/?id=CARE-01&fund=vet&place=penang&qty=6&unit=4500) · [Project writeup](WRITEUP.md) · [Notebook](Pawpost.ipynb) · [Reproduction guide](https://github.com/tjyyy3/pawpost/tree/main/research)

The [English walkthrough](https://raw.githubusercontent.com/tjyyy3/pawpost/main/submission/Pawpost-demo.mp4) runs for 2 minutes 44 seconds. The [MP4](Pawpost-demo.mp4) contains English narration and visible subtitles. [English SRT](Pawpost.en.srt) is also available for accessibility. Screen captures show the running studio. The edit shortens waiting and typing time. The narration is synthetic. The funds, transactions and rescue targets are fictional.

## Walkthrough

| Time | What to look for |
| --- | --- |
| 00:00 | Milo sends a postcard from Langkawi, then previews the Kuala Lumpur birthday set. |
| 00:18 | A fresh photo of Suki runs on this device. |
| 00:36 | Quick mode misses a piece of cushion. The owner fixes it by hand. |
| 00:48 | A personal note goes on the reverse. |
| 00:55 | Estimated fees, a simulated gift, PNG downloads and an opt-in invitation. |
| 01:15 | The rescue raises the example target from six to eight checkups, then reconciles a sample report. |
| 01:36 | Held-out pet segmentation and the quality check's misses. |
| 01:56 | Milo's fine fur against a bright sky, before and after. |
| 02:14 | Monthly assumptions and what a live pilot would require. |

## Gallery

| File | Caption |
| --- | --- |
| [Cover](cover.png) | A postcard from your pet. A gift for a rescue. |
| [Studio](studio.png) | Download the free front or preview the supporter set. |
| [Destinations](destinations.png) | Six Malaysian scenes. One portrait, computed once. |
| [Gift set](gift-set.png) | A birthday in Kuala Lumpur, ready to preview before deciding. |
| [Birthday studio](birthday.png) | A birthday greeting changes the front and suggests an editable note on the back. |
| [Greeting](greeting.png) | An optional single image combines the front with the private message for Mum. |
| [Fur comparison](fur-comparison.png) | One upload, two local models. Look at the fringe around Milo's ears. |
| [Message](message.png) | The pet becomes the stamp on a private note. |
| [Gift](gift.png) | A simulated RM 15 gift leaves RM 13.55 for vet visits after example fees. |
| [Rescue kit](rescue-kit.png) | The rescue sets a count and a unit cost, then shares a QR invitation. |
| [Report](settlement.png) | Two settled gifts and a refund fee leave RM 40.50 for CARE-01. |

[Download Milo’s birthday set](Milo-gift-set.zip) for four example PNGs. The ZIP and greeting are intended for a private recipient. The [public demo invitation](pet-invitation.png) leaves out the recipient and message.

## Hands-on checks

- [Fresh upload](fresh-photo.webp) is outside the preset library. Upload it to compare the two cutouts on your device.
- [QR invitation](invitation.png) opens the six-checkup example. It carries public settings only.
- [Example CSV](sample-drive.csv) uses integer sen. Load it into **Rescue kit → Check settled gifts** with drive ID CARE-01. Six visits at RM 45 leave a gap of RM 229.50 after the sample net of RM 40.50. The video changes the quantity to eight, so the gap there is RM 319.50.
- [Asset record](ASSETS.md) and [notices](https://github.com/tjyyy3/pawpost/blob/main/NOTICE.md) document the demo images and third-party components.

The offline notebook embeds numerical measurements and retrains two quality checks. The live studio runs the image models locally. No original benchmark photographs, payment credentials or private records are included.
