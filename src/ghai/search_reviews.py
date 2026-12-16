"""GitHub Search API: aylık AI review alan PR sayısı (Ocak 2024 – Kasım 2026). GH Archive serisinin bağımsız kontrolü.

Ölçü: o ay AÇILAN ve bugüne kadar en az bir review almış PR'lar (`-review:none`) içinde, listedeki bir botun
review ettiği PR'lar (`reviewed-by:app/<slug>`; birden çok reviewed-by aynı sorguda OR). Botlar:
configs/review_bots.yaml search_apps. GH Archive ölçüsünden farkı: orada PR yalnız 6 saatlik pencerede görülen
review'larla sayılıyor; burada PR'ın tüm geçmişi. Son aylar sağdan sansürlü (review için daha az süre geçti).

Kullanım: python -m ghai.search_reviews [--start 2024-01] [--end 2026-11]
Çıktı: results/tables/search_review_bots.csv (month, group, prs, reviewed_prs, all_prs, pct_of_reviewed, incomplete)
"""
from __future__ import annotations

import argparse
import csv
import subprocess
from datetime import datetime, timezone

import requests
import yaml

from .sampling import ROOT
from .search_probe import get, months

OUT = ROOT / "results" / "tables" / "search_review_bots.csv"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-01")
    ap.add_argument("--end", default="2026-11")
    a = ap.parse_args()
    apps: dict[str, str] = yaml.safe_load((ROOT / "configs" / "review_bots.yaml").read_text())["search_apps"]
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    groups = {"ai_any": " ".join(f"reviewed-by:app/{s}" for s in apps.values())} | \
             {k: f"reviewed-by:app/{s}" for k, s in apps.items()}
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "group", "prs", "reviewed_prs", "all_prs", "pct_of_reviewed",
                                           "incomplete", "fetched_utc"])
        w.writeheader()
        for mon, rng in months(a.start, a.end):
            allp = get(sess, "issues", f"is:pr created:{rng}")
            rev = get(sess, "issues", f"is:pr -review:none created:{rng}")
            for g, qual in groups.items():
                r = get(sess, "issues", f"is:pr {qual} created:{rng}")
                row = {"month": mon, "group": g, "prs": r["total_count"], "reviewed_prs": rev["total_count"],
                       "all_prs": allp["total_count"],
                       "pct_of_reviewed": round(100 * r["total_count"] / max(rev["total_count"], 1), 3),
                       "incomplete": r["incomplete_results"] or rev["incomplete_results"] or allp["incomplete_results"],
                       "fetched_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
                w.writerow(row)
                fh.flush()
            print(mon, {k: v for k, v in row.items() if k in ("reviewed_prs", "all_prs")}, flush=True)


if __name__ == "__main__":
    main()
