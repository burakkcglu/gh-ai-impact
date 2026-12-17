"""feat/ ve fix/ dallarındaki PR'ların gövdesinde AI aracı imzası payı (GitHub Search API, 2025-01 – 2026-11).

Her ay × dal öneki için toplam PR sayısı ve gövdesinde imza geçen PR sayısı aynı gün sorgulanır (`in:body`, tam ifade).
İmza alt sınırdır: kullanıcı imzayı kapatabilir ya da silebilir. Aylar yeniden eskiye çekilir.

Kullanım: python -m ghai.search_branch_body [--start 2025-01] [--end 2026-11]
Çıktı: results/tables/search_branch_body.csv (kaldığı yerden devam eder)
"""
from __future__ import annotations

import argparse
import csv
import subprocess
from datetime import datetime, timezone

import requests

from .sampling import ROOT
from .search_probe import get, months

OUT = ROOT / "results" / "tables" / "search_branch_body.csv"
PREFIXES = ("", "feat/", "fix/", "docs/", "chore/", "feature/", "claude/")
# Codex imzası ("chatgpt.com/codex") Eylül 2025'te codex/ dallarının %98.6'sında var, Kasım 2026'da neredeyse yok; bu yüzden ölçülmedi.
SIGNS = {"total": "", "claude_code": '("Generated with Claude Code" OR "claude.ai/code" OR "claude.com/claude-code") in:body'}
SKIP = {"2025-02", "2025-04", "2025-06", "2025-08", "2025-10", "2025-12", "2026-02", "2026-04", "2026-06", "2026-08"}  # iki ayda bir
FIELDS = ["month", "prefix", "signature", "query", "count", "incomplete", "fetched_utc"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-01")
    ap.add_argument("--end", default="2026-11")
    a = ap.parse_args()
    done = set()
    if OUT.exists():
        with open(OUT, newline="") as fh:
            done = {(r["month"], r["prefix"], r["signature"]) for r in csv.DictReader(fh)}
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    with open(OUT, "a", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        if not done:
            w.writeheader()
        for mon, rng in reversed(months(a.start, a.end)):
            if mon in SKIP:
                continue
            for p in PREFIXES:
                for s, cond in SIGNS.items():
                    if (mon, p or "all", s) in done:
                        continue
                    q = " ".join(x for x in ("is:pr", f"head:{p}" if p else "", cond, f"created:{rng}") if x)
                    j = get(sess, "issues", q)
                    w.writerow({"month": mon, "prefix": p or "all", "signature": s, "query": q, "count": j["total_count"],
                                "incomplete": j["incomplete_results"], "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
                    fh.flush()
            print(mon, "ok", flush=True)


if __name__ == "__main__":
    main()
