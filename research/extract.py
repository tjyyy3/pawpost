"""Derive a compact paper trail from official Oxford-IIIT Pet archives.

The archives are read in place. No pet photographs are written or redistributed.
"""
import argparse
import csv
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile
import time

import numpy as np
import onnxruntime as ort
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GRID = 320
Y, X = np.mgrid[:GRID, :GRID] + 0.5
ELLIPSE = ((X - 160) / 116) ** 2 + ((Y - 172) / 146) ** 2 <= 1
BORDER = (X < 8) | (Y < 8) | (X > 312) | (Y > 312)
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def rgb_input(pil):
    """Same center-of-pixel bilinear sample and normalization as the web code."""
    arr = np.asarray(pil.convert("RGB"))
    h, w = arr.shape[:2]
    row = np.clip((np.arange(GRID) + .5) * h / GRID - .5, 0, h - 1)
    col = np.clip((np.arange(GRID) + .5) * w / GRID - .5, 0, w - 1)
    y0, x0 = row.astype(int), col.astype(int)
    y1, x1 = np.minimum(y0 + 1, h - 1), np.minimum(x0 + 1, w - 1)
    ax, ay = (col - x0)[None, :, None], (row - y0)[:, None, None]
    def sample(rows):
        return arr[rows[:, None], x0] * (1 - ax) + arr[rows[:, None], x1] * ax
    pixels = sample(y0) * (1 - ay) + sample(y1) * ay
    normalized = (pixels / 255 - MEAN) / STD
    return np.ascontiguousarray(normalized.transpose(2, 0, 1)[None], dtype=np.float32)


def features(mask, width, height):
    """Only saliency geometry, uncertainty, and the input aspect ratio are used."""
    m = np.clip(mask.astype(np.float64), 0, 1)
    fg = m >= .5
    count = int(fg.sum())
    n = m.size
    diff = np.count_nonzero(fg[1:] != fg[:-1]) + np.count_nonzero(fg[:, 1:] != fg[:, :-1])
    rows, cols = fg.any(axis=1), fg.any(axis=0)
    box_h = np.ptp(np.flatnonzero(rows)) + 1 if count else 0
    box_w = np.ptp(np.flatnonzero(cols)) + 1 if count else 0
    mx = (m.sum(axis=0) @ X[0]) / max(m.sum(), 1e-9) / GRID
    my = (m.sum(axis=1) @ Y[:, 0]) / max(m.sum(), 1e-9) / GRID
    return {
        "coverage": count / n,
        "prob_mass": m.mean(),
        "peak": m.max(),
        "ambiguity": np.mean(4 * m * (1 - m)),
        "soft_band": np.mean((m >= .25) & (m < .75)),
        "faint_band": np.mean((m >= .025) & (m < .25)),
        "interior_error": (count - m[fg].sum()) / max(count, 1),
        "exterior_error": m[~fg].sum() / max(n - count, 1),
        "edge_share": m[BORDER].mean(),
        "center_mass": m[80:240, 80:240].mean(),
        "offset": abs(mx - .5),
        "vertical": my,
        "box_w": box_w / GRID,
        "box_h": box_h / GRID,
        "box_fill": count / max(box_w * box_h, 1),
        "contour": diff / GRID,
        "complexity": diff / max(count, 1) ** .5,
        "aspect": np.log(width / height),
    }


def scores(prob, trimap):
    known_fg, known_bg = trimap == 1, trimap == 2
    total = int(known_fg.sum())
    def iou(mask):
        return np.count_nonzero(mask & known_fg) / max(total + np.count_nonzero(mask & known_bg), 1)
    mask = prob >= .5
    tp = np.count_nonzero(mask & known_fg)
    fp = np.count_nonzero(mask & known_bg)
    return {
        "ellipse_iou": iou(ELLIPSE),
        "mask_iou": iou(mask),
        "strict_iou": tp / max(np.count_nonzero(mask | known_fg), 1),
        "precision": tp / max(tp + fp, 1),
        "recall": tp / max(total, 1),
        "unknown": (trimap == 3).mean(),
        "true_area": known_fg.mean(),
    }


def annotations(archive):
    metadata = {}
    trimaps = {}
    with tarfile.open(archive, "r:gz") as f:
        for item in f:
            path = Path(item.name)
            if item.name in {"annotations/trainval.txt", "annotations/test.txt"}:
                for line in f.extractfile(item).read().decode().splitlines():
                    key, breed, species, _ = line.split()
                    metadata[key] = [path.stem, int(breed), "cat" if species == "1" else "dog"]
            elif path.parent.name == "trimaps" and path.suffix == ".png" and not path.name.startswith("."):
                trimaps[path.stem] = f.extractfile(item).read()
    if len(metadata) != 7349 or not metadata.keys() <= trimaps.keys():
        raise ValueError("Official split lists or trimaps are incomplete")
    return metadata, trimaps


def session(provider="CPU", threads=2):
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    if provider == "Dml":
        options.enable_mem_pattern = False
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    name = provider + "ExecutionProvider"
    result = ort.InferenceSession(str(ROOT / "web/assets/u2netp.onnx"), options, providers=[name])
    if result.get_providers()[0] != name:
        raise RuntimeError(f"{name} unavailable")
    return result


def process(session, payload, truth):
    with Image.open(BytesIO(payload)) as image:
        width, height = image.size
        x = rgb_input(image)
    with Image.open(BytesIO(truth)) as trimap:
        truth_grid = np.asarray(trimap.resize((GRID, GRID), Image.Resampling.NEAREST))
    p = session.run(["1959"], {"input.1": x})[0][0, 0]
    if not np.isfinite(p).all():
        raise ValueError("Model returned a non-finite prediction")
    return {
        "fingerprint": hashlib.sha256(x.tobytes()).hexdigest()[:24],
        **features(p, width, height),
        **scores(p, truth_grid),
    }


def extract(data, output, provider, threads, limit):
    output.parent.mkdir(parents=True, exist_ok=True)
    meta, maps = annotations(data / "annotations.tar.gz")
    runner = session(provider, threads)
    print(f"Provider {runner.get_providers()}, ORT {ort.__version__}", flush=True)
    start = time.perf_counter()
    seen = set()
    with tarfile.open(data / "images.tar.gz", mode="r|gz", bufsize=1024*1024) as archive, \
            output.open("w", newline="", encoding="utf-8") as dest:
        writer = None
        for item in archive:
            name = Path(item.name).stem
            if name not in meta or not item.name.endswith(".jpg") or name in seen:
                continue
            values = process(runner, archive.extractfile(item).read(), maps[name])
            row = dict(zip(("id", "split", "breed", "species"), (name, *meta[name])))
            row.update({k: v if isinstance(v, str) else f"{v:.8g}" for k, v in values.items()})
            if writer is None:
                writer = csv.DictWriter(dest, fieldnames=row)
                writer.writeheader()
            writer.writerow(row)
            seen.add(name)
            if len(seen) % 250 == 0 or len(seen) == 10:
                dest.flush()
                print(f"{len(seen)}/{len(meta)} in {time.perf_counter()-start:.1f}s", flush=True)
            if limit and len(seen) >= limit:
                break
    if not limit and len(seen) != len(meta):
        raise ValueError(f"Missing {len(meta)-len(seen)} images")
    print(f"Wrote {len(seen)} observations in {time.perf_counter()-start:.1f}s", flush=True)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--data", type=Path, default=ROOT / ".cache")
    args.add_argument("--out", dest="output", type=Path, default=ROOT / ".cache" / "scores.csv")
    args.add_argument("--provider", choices=["CPU", "Dml"], default="CPU")
    args.add_argument("--threads", type=int, default=2)
    args.add_argument("--limit", type=int)
    extract(**vars(args.parse_args()))
