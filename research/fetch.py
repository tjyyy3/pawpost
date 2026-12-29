"""Fetch and verify research inputs. No PetFinder site access, keys or sign-in."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OXFORD = "https://www.robots.ox.ac.uk/~vgg/data/pets/data/"
NETWORK = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"
INPUTS = [
    ("images.tar.gz", OXFORD + "images.tar.gz", "5c4f3ee8e5d25df40f4fd59a7f44e54c"),
    ("annotations.tar.gz", OXFORD + "annotations.tar.gz", "95a8c909bbe2e81eed6a22bccdf3f68f"),
    ("u2netp.onnx", NETWORK, "8e83ca70e441ab06c318d82300c84806"),
]


def fetch_one(destination, url, digest):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file():
        with destination.open("rb") as handle:
            if hashlib.file_digest(handle, "md5").hexdigest() == digest:
                print("Checked", destination.name, flush=True)
                return
        raise ValueError(f"Existing {destination} has an unexpected digest")
    temp = destination.with_name(destination.name + ".part")
    with requests.get(url, stream=True, timeout=(20, 140)) as response:
        response.raise_for_status()
        with temp.open("wb") as out:
            for chunk in response.iter_content(512 * 1024):
                out.write(chunk)
    with temp.open("rb") as handle:
        if hashlib.file_digest(handle, "md5").hexdigest() != digest:
            raise ValueError(f"Downloaded {destination.name} has an unexpected digest")
    temp.rename(destination)
    print("Verified", destination.name, destination.stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / ".cache")
    args = parser.parse_args()
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(fetch_one, (ROOT / "web" / "assets" if name.endswith(".onnx") else args.data) / name, url, checksum)
                for name, url, checksum in INPUTS]
        for job in jobs:
            job.result()
