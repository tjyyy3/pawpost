# Reproducing Pawpost

## Offline path

Open [Pawpost.ipynb](../submission/Pawpost.ipynb) in Kaggle or Jupyter. All 7,349 rows for each path and a separate 370-image paired edge audit are embedded. The inputs are frozen numerical measurements. Run all cells with internet off, without a GPU or a token. Check the two exported JavaScript predictors under `pawpost-results`. The model files on this site were verified with Python 3.12, NumPy 2.5.1, pandas 2.3.3, scikit-learn 1.4.2 and Matplotlib 3.10.8. Versions can affect last-bit rounding.

Rebuild the executed notebook from the committed summary tables and implementation with `python tools/notebook.py --work .cache/notebook`. This also checks that both reconstructed predictor files equal the released versions. The notebook generator is intended for the release environment above.

## From source images

Public evaluation set from [Parkhi et al.](https://www.robots.ox.ac.uk/~vgg/data/pets/). The scripts use the split manifests and read the two archives directly. No personal pet photos are needed. The public archive includes files outside the 7,349 entries in the official split lists. The primary target is the single labelled subject. Unknown pixels are omitted, then scored as background in a sensitivity check. Each split has seven reference masks with no foreground on the evaluation grid. See the [pre-evaluation plan](protocol.md).

In a clean checkout on a machine with a local Python environment, the following regenerates the underlying observations. Use a separate checkout for regeneration if retaining existing model files matters. The last step writes the trained quality estimators and result JSON files.

```sh
python research/fetch.py
python research/extract.py
python research/test_detail.py --full --out .cache/detail-full.csv
python tests/edges.py --split test --per-breed 10 --out .cache/edge-test-final.csv
python research/assemble.py --data .cache
python research/study.py .cache/scores.csv .cache/results
python research/study.py .cache/detail-table.csv .cache/detail-results --mode detail
python tests/model_check.py --data .cache
```

The last test compares the saved web predictors with the regenerated scores. For a Windows rebuild including copying new files into the site, `research/rebuild.ps1` wraps the last four steps. Our image pass used ONNX Runtime DirectML 1.24.4 with `--provider Dml` on Windows. The CPU path is available for portability. Execution time, floating-point results, resized pixels and marginal decisions can differ across providers. Use a clean output file when changing providers because the long detail benchmark resumes completed IDs.

**Inputs and boundaries.** A coarse mask or a fine alpha map is reduced to 18 inference-time measurements. Foreground size, confidence bands, centre of mass, contour transitions and aspect ratio inform a logistic risk model. A five-fold grouped comparison with shallow boosting selects on development Brier score. No ground-truth fields or filenames enter risk inference. Neither model determines how much an owner should pay. Our real outcome data concern pixels, not willingness to pay.

**Fur against sky.** The quick path uses a 320-pixel RGB guided filter with local foreground/background projections. On four images per breed in development we inspected the balance of known foreground loss and known background spill. We changed the blend and transition width, then audited ten test images per breed. The quick comparison uses the JavaScript matte in a local browser. The detail audit resizes the 8-bit ONNX alpha at source resolution. It is a proxy for the displayed silhouette. The 370 rows are a subset of the official test, not an extra test set. The studio separately estimates foreground RGB to reduce background colour contamination. The trimaps do not supply exact translucent-hair colour.

## Optional refinement and the economics of a free front

The notebook reuses the original Quick warning threshold. This follow-up is a descriptive replay after the headline results were known. It compares a warning-based request policy with random selection at the same average rate, plus Quick-only and universal requests. It counts a rejected Fine result as retaining the Quick score. The app can also show the original frame, for which no cutout IoU is defined. The observed 94.2% raw Fine score and the 94.46% universal-request score have different fallback rules.

No image-level conversion labels exist. We instead calculate the number of gifts needed at RM 5, 10, 15 and 30 to match the same reference proceeds. The six-scene cold-start inventory is measured by [the offer test](../tests/offers.py). Profile the decoded asset sizes separately from wire bytes, in particular when GitHub serves the weights with gzip. The free download, gift PNGs, ZIP and QR poster are produced on the device.

## Rebuilding the optional ONNX graph

The release already contains both graphs. [U²-Net-p](https://github.com/danielgatis/rembg/blob/main/rembg/sessions/u2netp.py) is unchanged. The optional graph is our conversion of [BiRefNet Lite Matting](https://huggingface.co/ZhengPeng7/BiRefNet_lite-matting/tree/7eb42d5a026708c6e032cf862a071c81aaf5fbdc). Use a separate export environment. Our export used torch 2.2.2 CPU, torchvision 0.17.2, numpy 1.26.4, timm 1.0.12, einops 0.8.1, transformers 4.46.3, kornia 0.7.4, safetensors 0.5.3 and onnx 1.17.0.

Download and inspect the pinned `birefnet.py`, `BiRefNet_config.py`, `config.json` and `model.safetensors` into `.cache/birefnet`. The export imports their architecture locally. Run `python research/export_matte.py --source .cache/birefnet --side 512 --out .cache/graphs`. The script tests the grid sampler against torchvision's deformable convolution for 1, 3 and 7 pixel kernels. Input is one ImageNet-normalized RGB image. Parameters are stored at half precision and promoted to float32. The 512-pixel export is fixed-shape. The hosted weights have SHA-256 `49616bd17ad2d3a1ca73762ee0042861584cc857b0296c5b58af90b473fa7447`.

The deployed graph is 92,033,780 bytes after HTTP decompression. [The worker](../web/fine.js) uses that decoded size to allocate one buffer, show progress even through gzip and detect a truncated response. If you replace the graph, update `decodedBytes` to match the new file. The Quick worker also tracks the unpacked sizes of the runtime and the small model in `web/segment.js`. Run `python tests/recovery.py` to exercise partial downloads, cancellation, a 503 response and a successful retry.

The three preset masks are generated with the same runtime as new photos. Recreate them with `python tests/cache_samples.py`. The extra [test image](../submission/fresh-photo.webp) has no preset entry. Software and data attribution is in [NOTICE.md](../NOTICE.md).
