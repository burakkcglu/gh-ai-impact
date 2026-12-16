"""GitHub Search API: ajan dal öneklerinden açılan PR'lar (aylık), PR'ı kimin açtığından bağımsız.

`head:<önek>` niteleyicisi dal adının başına göre eşleşir (2026-12-16'da denendi: Mart 2026'da `head:copilot/`
314,199 PR, bunun 309,150'si Copilot hesabından). Her önek için toplam, ajan hesabından açılan ve diğerleri.
Çıktı: results/tables/search_branch_prs.csv. Kullanım: python -m ghai.search_branches [--start 2025-01 --end 2026-11]
"""
from __future__ import annotations

import argparse
import calendar
import csv
import subprocess
import time
from datetime import datetime, timezone

import requests

from .sampling import ROOT

PREFIXES = {"copilot": ("copilot/", "app/copilot-swe-agent"), "codex": ("codex/", None),
            "claude": ("claude/", "app/claude"), "cursor": ("cursor/", "app/cursor"), "devin": ("devin/", "app/devin-ai-integration")}
OUT = ROOT / "results" / "tables" / "search_branch_prs.csv"


def months(a: str, b: str) -> list[str]:
    y, m = map(int, a.split("-")); out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}"); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-01")
    ap.add_argument("--end", default="2026-11")
    a = ap.parse_args()
    tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})

    def count(q: str) -> tuple[int, bool]:
        for i in range(6):
            r = s.get("https://api.github.com/search/issues", params={"q": q, "per_page": 1}, timeout=60)
            time.sleep(2.2)
            if r.ok:
                j = r.json(); return j["total_count"], j["incomplete_results"]
            time.sleep(15 * (i + 1))
        raise RuntimeError(q)

    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["month", "agent", "prefix", "prs", "by_agent_account", "incomplete", "fetched_utc"])
        for mo in months(a.start, a.end):
            y, m = map(int, mo.split("-"))
            rng = f"{mo}-01..{mo}-{calendar.monthrange(y, m)[1]:02d}"
            for ag, (pre, app) in PREFIXES.items():
                n, inc = count(f"is:pr head:{pre} created:{rng}")
                k = count(f"is:pr head:{pre} author:{app} created:{rng}")[0] if app else ""
                w.writerow([mo, ag, pre, n, k, inc, datetime.now(timezone.utc).isoformat(timespec="seconds")])
                fh.flush()
            print(mo, flush=True)


if __name__ == "__main__":
    main()
