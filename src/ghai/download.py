"""Örneklem dosyalarını indirir: paralel, yeniden denemeli, kaldığı yerden devam eder.

Kullanım: python -m ghai.download [--day YYYY-MM-DD] [--workers 6] [--extension | --alt]
--extension: configs/sampling.yaml extension bloğu (Ekim 2025 – Aralık 2026), data/raw_ext/ altına.
--alt: alt_sample bloğu (ikinci örnekleme kuralı, 12 ay), data/raw_alt/ altına.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests
import urllib3
from tqdm import tqdm

from .sampling import ROOT, Sample, load_config, sample_list

RAW = ROOT / "data" / "raw"
RAW_EXT = ROOT / "data" / "raw_ext"
RAW_ALT = ROOT / "data" / "raw_alt"
ALT = False  # --alt ile True: tüm dosyalar RAW_ALT altına
EXT_FIRST = "2025-10-01"  # bu tarihten sonraki dosyalar uzatma örneklemi
LOG = ROOT / "results" / "logs" / "download_log.csv"


def target(s: Sample) -> Path:
    root = RAW_ALT if ALT else RAW_EXT if s.day.isoformat() >= EXT_FIRST else RAW
    return root / f"{s.day:%Y}" / f"{s.day:%m}" / f"{s.key}.json.gz"


def gzip_ok(path: Path) -> bool:
    """gzip -t eşdeğeri: dosyayı sonuna kadar açar (CRC dahil)."""
    try:
        with gzip.open(path, "rb") as fh:
            while fh.read(1 << 22):
                pass
        return True
    except (OSError, EOFError, zlib.error):
        return False


def fetch(s: Sample, retries: int = 4) -> dict[str, object]:
    dst = target(s)
    dst.parent.mkdir(parents=True, exist_ok=True)
    row: dict[str, object] = {"file": s.key, "status": "failed", "bytes": 0, "seconds": 0.0, "attempts": 0}
    if dst.exists():
        # .part -> tam ad taşıma yalnızca doğrulamadan sonra yapılır; var olan dosya sağlamdır.
        return row | {"status": "skipped", "bytes": dst.stat().st_size}
    part = dst.with_suffix(".part")
    start = time.time()
    for attempt in range(1, retries + 1):
        row["attempts"] = attempt
        try:
            with requests.get(s.url, stream=True, timeout=60) as r:
                r.raise_for_status()
                expected = int(r.headers["content-length"])
                with open(part, "wb") as fh:
                    for chunk in r.raw.stream(1 << 20, decode_content=False):
                        fh.write(chunk)
            if part.stat().st_size == expected and gzip_ok(part):
                part.rename(dst)
                return row | {"status": "ok", "bytes": expected, "seconds": round(time.time() - start, 1)}
            row["status"] = "corrupt"
        except (requests.RequestException, urllib3.exceptions.HTTPError, OSError, KeyError) as exc:
            row["status"] = f"error:{type(exc).__name__}"
        time.sleep(2 ** attempt)
    part.unlink(missing_ok=True)
    return row | {"seconds": round(time.time() - start, 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", help="yalnızca bu günün dosyaları")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--extension", action="store_true")
    ap.add_argument("--alt", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    if args.alt:
        global ALT
        ALT = True
        cfg = cfg | cfg["alt_sample"]
    if args.extension:
        ext = cfg["extension"]
        cfg = cfg | {"start_month": ext["start_month"], "end_month": ext["end_month"]}
    samples = sample_list(cfg)
    if args.alt and len(samples) != cfg["expected_files"]:
        raise SystemExit(f"alt: beklenen {cfg['expected_files']}, üretilen {len(samples)}")
    if args.extension and len(samples) != cfg["extension"]["expected_files"]:
        raise SystemExit(f"uzatma: beklenen {cfg['extension']['expected_files']}, üretilen {len(samples)}")
    if args.day:
        samples = [s for s in samples if s.day.isoformat() == args.day]
        if not samples:
            raise SystemExit(f"{args.day} örneklemde yok")
    start = time.time()
    rows = []
    with ThreadPoolExecutor(args.workers) as pool:
        for fut in tqdm(as_completed([pool.submit(fetch, s) for s in samples]), total=len(samples)):
            rows.append(fut.result())
    wall = time.time() - start
    LOG.parent.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["run_utc", *rows[0]])
        if new:
            w.writeheader()
        stamp = datetime.now(timezone.utc).strftime("%FT%TZ")
        w.writerows({"run_utc": stamp, **r} for r in sorted(rows, key=lambda r: str(r["file"])))
    got = sum(int(r["bytes"]) for r in rows if r["status"] == "ok")
    failed = [r["file"] for r in rows if r["status"] not in ("ok", "skipped")]
    print(f"indirilen {got/1e9:.2f} GB, {wall:.0f} s, {got/1e6/max(wall,1e-9):.1f} MB/s; başarısız: {failed}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
