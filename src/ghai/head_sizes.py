"""Örneklemdeki dosyaların boyutunu HEAD isteğiyle ölçer (indirme yapmaz).

Çıktı: results/tables/sample_sizes_head.csv
"""
from __future__ import annotations

import csv
from concurrent.futures import ThreadPoolExecutor

import requests

from .sampling import ROOT, Sample, load_config, sample_list


def head(s: Sample) -> tuple[str, int, int]:
    for attempt in range(4):
        try:
            r = requests.head(s.url, timeout=30)
            return s.key, r.status_code, int(r.headers.get("content-length", 0))
        except requests.RequestException:
            if attempt == 3:
                return s.key, -1, 0
    return s.key, -1, 0


def main() -> None:
    samples = sample_list(load_config())
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(head, samples))
    with open(ROOT / "results" / "tables" / "sample_sizes_head.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "status", "bytes"])
        w.writerows(rows)
    ok = [b for _, s, b in rows if s == 200]
    print(f"{len(ok)}/{len(rows)} erişilebilir, toplam {sum(ok)/1e9:.2f} GB gz")
    print("sorunlu:", [r for r in rows if r[1] != 200 or r[2] < 1_000_000])


if __name__ == "__main__":
    main()
