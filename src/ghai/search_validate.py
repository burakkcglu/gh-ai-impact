"""Search API ile GH Archive örnekleminin örtüşen dönemde (Ocak–Eylül 2025) karşılaştırılması.

Her ay ve ajan için: açılan PR'lar içinde ajan hesabının payı (%), iki kaynakta ayrı ayrı.
GH Archive: ayın 2. Çarşambası 12–17 UTC, PullRequestEvent opened, pr_agent_login_tool (yalnız login sinyali).
Search API: o ay açılan PR'lar (search_agent_prs.csv). Mayıs 2025 sonrası GH Archive olay kaybı oranları
etkilemez varsayımıyla (CLAUDE.md) paylar karşılaştırılır; mutlak sayılar karşılaştırılmaz.

Kullanım: python -m ghai.search_validate
Çıktı: results/tables/search_vs_gharchive.csv, results/tables/search_vs_gharchive_summary.csv
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from .sampling import ROOT

T = ROOT / "results" / "tables"
AGENTS = ["copilot", "devin", "jules", "claude"]


def gharchive() -> pd.DataFrame:
    d = ds.dataset(ROOT / "data/parquet/events", format="parquet", partitioning="hive")
    t = d.to_table(columns=["year", "month", "pr_agent_login_tool"],
                   filter=(pc.field("year") == 2025) & (pc.field("month") <= 9)
                   & (pc.field("type") == "PullRequestEvent") & (pc.field("action") == "opened")).to_pandas()
    t["m"] = t.year.astype(str) + "-" + t.month.astype(int).map("{:02d}".format)
    opened = t.groupby("m").size()
    rows = []
    for a in AGENTS:
        n = t[t.pr_agent_login_tool == a].groupby("m").size().reindex(opened.index, fill_value=0)
        rows += [{"month": m, "agent": a, "gha_opened_all": int(opened[m]), "gha_agent": int(n[m])} for m in opened.index]
    return pd.DataFrame(rows)


def main() -> None:
    s = pd.read_csv(T / "search_agent_prs.csv")
    s = s[s.month <= "2025-09"]
    allpr = s[s.group == "all"].set_index("month").opened
    s = s[s.group.isin(AGENTS)].rename(columns={"group": "agent", "opened": "api_agent"})
    s["api_opened_all"] = s.month.map(allpr)
    df = gharchive().merge(s[["month", "agent", "api_agent", "api_opened_all"]], on=["month", "agent"])
    df["gha_pct"] = (100 * df.gha_agent / df.gha_opened_all).round(4)
    df["api_pct"] = (100 * df.api_agent / df.api_opened_all).round(4)
    df.to_csv(T / "search_vs_gharchive.csv", index=False)
    summ = []
    for a, g in df.groupby("agent"):
        g = g[(g.gha_agent > 0) | (g.api_agent > 0)]
        r = np.corrcoef(g.gha_pct, g.api_pct)[0, 1] if len(g) > 2 and g.gha_pct.std() > 0 else np.nan
        summ.append({"agent": a, "months": len(g), "pearson_r_pct": round(float(r), 3),
                     "median_ratio_api_over_gha": round(float((g.api_pct / g.gha_pct.replace(0, np.nan)).median()), 2),
                     "gha_agent_total": int(g.gha_agent.sum()), "api_agent_total": int(g.api_agent.sum())})
    pd.DataFrame(summ).to_csv(T / "search_vs_gharchive_summary.csv", index=False)
    print(df.to_string())
    print(pd.DataFrame(summ).to_string())


if __name__ == "__main__":
    main()
