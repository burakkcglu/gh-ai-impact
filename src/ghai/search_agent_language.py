"""GitHub Search API: ajan dallarından açılan PR'ların repo diline göre dağılımı, 2025 Q3 – 2026 Q4 (çeyreklik).

Her çeyrek ve dil için `is:pr language:"<dil>" created:<çeyrek>` (tüm PR'lar) ile `is:pr head:<önek> language:"<dil>"`
(ajan dalı) sayılır; ayrıca dil filtresiz toplamlar. Dil = repo'nun birincil dili (Search API `language:`).
Diller: GH Archive'da en sık PR alan diller (tables/pr_language_monthly.csv) + Jupyter Notebook.
Son çeyrek (2026 Q4) yalnız Ekim–Kasım (veri 2026-12'de çekildi).

Kullanım: python -m ghai.search_agent_language
Çıktı: results/tables/search_agent_language.csv (quarter, group, language, prs, incomplete, fetched_utc)
"""
from __future__ import annotations

import csv
import subprocess
from datetime import datetime, timezone

import requests

from .sampling import ROOT
from .search_probe import get

OUT = ROOT / "results" / "tables" / "search_agent_language.csv"
QUARTERS = {"2025Q3": "2025-07-01..2025-09-30", "2025Q4": "2025-10-01..2025-12-31",
            "2026Q1": "2026-01-01..2026-03-31", "2026Q2": "2026-04-01..2026-06-30",
            "2026Q3": "2026-07-01..2026-09-30", "2026Q4": "2026-10-01..2026-11-30"}
GROUPS = {"all": "", "claude": "head:claude/", "codex": "head:codex/", "cursor": "head:cursor/",
          "copilot": "head:copilot/"}
LANGS = ["Python", "TypeScript", "JavaScript", "HTML", "Java", "Go", "C++", "Rust", "C#", "PHP", "Jupyter Notebook"]


def main() -> None:
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["quarter", "group", "language", "prs", "incomplete", "fetched_utc"])
        w.writeheader()
        for q, rng in QUARTERS.items():
            for g, qual in GROUPS.items():
                for lang in [None] + LANGS:
                    lq = f'language:"{lang}"' if lang else ""
                    query = " ".join(p for p in ["is:pr", qual, lq, f"created:{rng}"] if p)
                    d = get(sess, "issues", query)
                    w.writerow({"quarter": q, "group": g, "language": lang or "(all)", "prs": d["total_count"],
                                "incomplete": d["incomplete_results"],
                                "fetched_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat()})
                    fh.flush()
                print(q, g, flush=True)


if __name__ == "__main__":
    main()
