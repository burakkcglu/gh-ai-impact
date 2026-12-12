"""GitHub Search API denemesi: AI sinyallerinin aylık toplam sayıları (GH Archive'ın Ekim 2025 kırpmasından etkilenmez).

Her sorgu için yalnız total_count ve incomplete_results okunur (per_page=1). Arama hız sınırı 30/dk: istekler arası 2.1 s,
403/429'da sıfırlanma zamanına kadar beklenir. Token `gh auth token` ile bellekte alınır, dosyaya yazılmaz.

Kullanım: python -m ghai.search_probe [--start 2025-01] [--end 2026-11] [--repeat 1]
Çıktı: results/tables/search_api_probe.csv (repeat>1 ise aynı sorgu tekrarları, kararlılık kontrolü için)
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import time
from datetime import date, datetime, timedelta, timezone

import requests

from .sampling import ROOT

OUT = ROOT / "results" / "tables" / "search_api_probe.csv"
# (ad, uç nokta, sorgu şablonu); {r} = tarih aralığı
QUERIES = [
    ("all_pr", "issues", "is:pr created:{r}"),
    ("copilot_agent_pr", "issues", "is:pr author:app/copilot-swe-agent created:{r}"),
    ("devin_pr", "issues", "is:pr author:app/devin-ai-integration created:{r}"),
    ("claude_coauthor_commit", "commits", '"Co-Authored-By: Claude" committer-date:{r}'),
    ("anthropic_noreply_commit", "commits", '"noreply@anthropic.com" committer-date:{r}'),
    ("claude_code_generated_commit", "commits", '"Generated with Claude Code" committer-date:{r}'),
]


def months(start: str, end: str) -> list[tuple[str, str]]:
    y, m = map(int, start.split("-"))
    out = []
    while f"{y}-{m:02d}" <= end:
        first = date(y, m, 1)
        nxt = date(y + (m == 12), m % 12 + 1, 1)
        out.append((f"{y}-{m:02d}", f"{first}..{nxt - timedelta(days=1)}"))
        y, m = y + (m == 12), m % 12 + 1
    return out


def get(sess: requests.Session, ep: str, q: str) -> dict:
    for attempt in range(6):
        try:
            r = sess.get(f"https://api.github.com/search/{ep}", params={"q": q, "per_page": 1}, timeout=120)
        except requests.ConnectionError:  # commit araması ağır sorgularda bağlantıyı kesebiliyor
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code >= 500:
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code in (403, 429):
            reset = int(r.headers.get("x-ratelimit-reset", time.time() + 60))
            time.sleep(max(5, reset - time.time() + 2))
            continue
        r.raise_for_status()
        time.sleep(2.1)
        return r.json()
    raise RuntimeError(f"search failed after retries: {q}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-01")
    ap.add_argument("--end", default="2026-11")
    ap.add_argument("--repeat", type=int, default=1)
    a = ap.parse_args()
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "signal", "endpoint", "query", "rep", "total_count",
                                           "incomplete_results", "fetched_utc"])
        w.writeheader()
        for rep in range(1, a.repeat + 1):
            for mon, rng in months(a.start, a.end):
                for name, ep, tpl in QUERIES:
                    q = tpl.format(r=rng)
                    d = get(sess, ep, q)
                    row = {"month": mon, "signal": name, "endpoint": ep, "query": q, "rep": rep,
                           "total_count": d["total_count"], "incomplete_results": d["incomplete_results"],
                           "fetched_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
                    w.writerow(row)
                    fh.flush()
                    print(mon, name, d["total_count"], d["incomplete_results"], flush=True)


if __name__ == "__main__":
    main()
