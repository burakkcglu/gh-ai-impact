"""Rapordaki trend sayılarını tek tabloda toplar (kaynak: monthly_*.csv). Çıktı: results/tables/report_numbers.csv"""
from __future__ import annotations

import csv
from statistics import mean

from .full_check import write
from .sampling import ROOT

T = ROOT / "results" / "tables"


def rd(n: str) -> list[dict]:
    with open(T / n) as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    out = []
    cnt = {r["month"]: r for r in rd("monthly_counts.csv") if r["scope"] == "human"}
    base = [f"2021-{m:02d}" for m in range(1, 7)]
    for col in ("pushes", "prs_opened", "new_repos"):
        b = mean(float(cnt[m][col]) for m in base)
        last = mean(float(cnt[f"2025-{m:02d}"][col]) for m in (2, 3, 4))
        out.append({"name": f"human_{col}_index_FebApr2025_vs_JanJun2021", "value": round(100 * last / b, 1)})
    ai = {r["month"]: r for r in rd("monthly_ai.csv")}
    for m in ("2025-05", "2025-06", "2025-09"):
        for k in ("trailer_pct", "trailer_or_author_pct", "pr_agent_pct"):
            out.append({"name": f"{k}_{m}", "value": ai[m][k]})
    rat = {(r["group"], r["month"]): r for r in rd("monthly_ratios.csv")}
    for g in ("human", "ai_agent"):
        ms = [f"2025-{m:02d}" for m in (6, 7, 8, 9)]
        c = sum(int(rat[g, m]["closed"]) for m in ms); mg = sum(int(rat[g, m]["merged"]) for m in ms)
        out.append({"name": f"merge_rate_{g}_JunSep2025", "value": round(100 * mg / c, 1)})
    ms = [f"2025-{m:02d}" for m in (1, 2, 3, 4)]
    c = sum(int(rat["human", m]["closed"]) for m in ms); mg = sum(int(rat["human", m]["merged"]) for m in ms)
    out.append({"name": "merge_rate_human_JanApr2025", "value": round(100 * mg / c, 1)})
    ms = [f"2021-{m:02d}" for m in range(1, 7)]
    c = sum(int(rat["human", m]["closed"]) for m in ms); mg = sum(int(rat["human", m]["merged"]) for m in ms)
    out.append({"name": "merge_rate_human_JanJun2021", "value": round(100 * mg / c, 1)})
    for k in ("median_pr_lines", "median_open_hours"):
        for m in ("2021-06", "2025-09"):
            out.append({"name": f"human_{k}_{m}", "value": rat["human", m][k]})
    write(T, "report_numbers.csv", out)
    for r in out:
        print(r["name"], r["value"])


if __name__ == "__main__":
    main()
