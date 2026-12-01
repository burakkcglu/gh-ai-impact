"""data/label_short.csv (ekip üyesi etiketi) -> results/tables/label_short_summary.csv ve agent_login_floor.csv

Örnek katmanlıdır (işaretli her tür/araç için bir satır, 8 işaretsiz); popülasyon precision'ı değildir.
"""
from __future__ import annotations

import csv
from collections import defaultdict

from .full_check import write
from .sampling import ROOT

T = ROOT / "results" / "tables"


def main() -> None:
    with open(ROOT / "data" / "label_short.csv", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    a, b, _ = list(rows[0])[:3]
    agg: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        g = "commit_unflagged" if r["kuralin_araci"] == "none" else r["kind"]
        x = agg[g]
        x[0] += 1
        x[1] += r[a].strip() == "1"
        x[2] += r[a].strip() == "?"
        x[3] += g != "commit_unflagged" and r[b].strip() == "1"
    write(T, "label_short_summary.csv", [{"group": g, "n": v[0], "labelled_ai": v[1], "uncertain": v[2], "tool_correct": v[3]}
                                         for g, v in sorted(agg.items())])
    with open(T / "monthly_ai.csv") as fh:
        ai = list(csv.DictReader(fh))
    write(T, "agent_login_floor.csv", [{"month": r["month"], "prs_opened": r["prs_opened"], "pr_login": r["pr_login"],
          "pr_login_pct": round(100 * int(r["pr_login"]) / int(r["prs_opened"]), 3), "pr_agent_any": r["pr_agent_any"],
          "pr_agent_pct": r["pr_agent_pct"]} for r in ai if r["month"] >= "2025-01"])


if __name__ == "__main__":
    main()
