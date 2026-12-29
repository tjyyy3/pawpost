# Pawpost attribution and distribution

Original application, test, model conversion and notebook code are distributed under the [MIT license](LICENSE). Original documentation, report text, presentation graphics, and demo materials are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) to the extent the contributors hold the applicable rights. Credit Pawpost contributors and identify changes. No endorsement by the competition host, payment processor, or any rescue is implied. Third-party components retain their terms.

## Runtime inventory

- [U²-Net](https://github.com/xuebinqin/U-2-Net) by Xuebin Qin and colleagues. The quick path uses the [rembg U²-Net-p ONNX distribution](https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx), unmodified. See [Apache 2.0](web/assets/licenses/u2net.txt) and the [rembg MIT license](web/assets/licenses/rembg.txt).
- [BiRefNet Lite Matting](https://huggingface.co/ZhengPeng7/BiRefNet_lite-matting/tree/7eb42d5a026708c6e032cf862a071c81aaf5fbdc) by Zheng Peng and colleagues. [MIT license](web/assets/licenses/birefnet.txt). We converted the released parameters to a fixed-size ONNX inference graph with a standard grid sampler and half-precision weight storage. No training on user images.
- [PyMatting](https://github.com/pymatting/pymatting) by Germer and colleagues. The local multilevel foreground reconstruction in `web/foreground.js` adapts the [algorithm](https://arxiv.org/abs/2006.14970) and its reference implementation for a bounded image pyramid in JavaScript. See [MIT license](web/assets/licenses/pymatting.txt). The quick path also draws on [guided filtering](https://arxiv.org/abs/1505.00996) by He and Sun.
- [ONNX Runtime Web 1.22.0](https://www.npmjs.com/package/onnxruntime-web/v/1.22.0) by Microsoft. The three files under `web/assets/runtime/ort*` are from its WebAssembly release. [MIT license](web/assets/licenses/onnxruntime.txt) and [notices](web/assets/licenses/onnxruntime-notices.txt).
- [QR Code Generator 2.0.4](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase. Used to generate an invitation locally. [MIT license](web/assets/licenses/qrcode.txt).
- [DM Sans](web/assets/licenses/dm-sans.txt), [Fraunces](web/assets/licenses/fraunces.txt) and [Caveat](web/assets/licenses/caveat.txt). Latin WOFF2 subsets distributed by Fontsource, under the SIL Open Font License.
- [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/), Parkhi, Vedaldi, Zisserman and Jawahar, *Cats and Dogs*, CVPR 2012. The notebook includes derived numerical summaries, reference IDs and annotation measurements. The original photographs and trimap files are not redistributed. Obtain the source archives from the authors and observe their terms.
- The example photographs, landscapes and extra test photo are [AI-generated examples](submission/ASSETS.md). They show no actual beneficiaries. Screenshots and the video show the running product. Example records are entirely fictional.

## Distribution boundaries

The walkthrough uses synthetic English narration, original text and captures of the running application. The demonstration is edited for length. The comparison image shows the same crop of each browser output. There is no music.

The demo serves no payment page, receives no card details and contacts no PetFinder.my application endpoint. Keep notices with redistributions. A production fundraising pilot needs a participating rescue, an approved processor, consent for public claims, and an appropriate host. Do not use GitHub Pages for real transactions.
