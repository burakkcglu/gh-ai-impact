"""Dil kırılımı ve commit granularity (GH Archive, data/parquet/events).

language     açılan PR'ların repo diline göre payı (pull_request.base.repo.language; yalnız PR olaylarında var),
             insan ve AI işaretli PR'lar ayrı (AI = ajan hesabı veya ajan dal öneki). Ocak 2021 – Eylül 2025.
             -> results/tables/pr_language_monthly.csv, pr_language_ai.csv
granularity  push başına commit (payload.size), PR başına commit ve satır (kapanan PR'lar), insan aktörler.
             Mutlak sayı değil oran/medyan olduğu için Eylül 2025'e kadar. -> results/tables/granularity_monthly.csv
Kullanım: python -m ghai.ecosystem {language,granularity}
"""
from __future__ import annotations

import argparse

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from .sampling import ROOT

TAB = ROOT / "results" / "tables"
TOP = 12


def events(cols: list[str], flt) -> pd.DataFrame:
    d = ds.dataset(ROOT / "data/parquet/events", format="parquet", partitioning="hive")
    t = d.to_table(columns=cols + ["year", "month"], filter=flt).to_pandas()
    t["ym"] = t.year.astype(str) + "-" + t.month.astype(int).map("{:02d}".format)
    return t[t.ym <= "2025-09"]


def language() -> None:
    t = events(["action", "pr_language", "pr_author_class", "pr_branch_tool"],
               (pc.field("type") == "PullRequestEvent") & (pc.field("action") == "opened"))
    t["grp"] = "other"
    t.loc[t.pr_author_class == "human", "grp"] = "human"
    t.loc[(t.pr_author_class == "ai_agent") | t.pr_branch_tool.notna(), "grp"] = "ai"
    t = t[t.grp != "other"]
    t["lang"] = t.pr_language.fillna("(none)")
    top = t[t.grp == "human"].lang.value_counts().index[:TOP]
    t.loc[~t.lang.isin(top), "lang"] = "Other"
    m = t.groupby(["ym", "grp", "lang"]).size().rename("prs").reset_index()
    m["pct"] = (100 * m.prs / m.groupby(["ym", "grp"]).prs.transform("sum")).round(3)
    m.to_csv(TAB / "pr_language_monthly.csv", index=False)
    # 2025 Haziran–Eylül: AI ve insan PR'larında dil payı yan yana
    r = t[t.ym.between("2025-06", "2025-09")].groupby(["grp", "lang"]).size().unstack(0, fill_value=0)
    for g in r.columns:
        r[f"{g}_pct"] = (100 * r[g] / r[g].sum()).round(2)
    r = r.sort_values("human", ascending=False)
    r.to_csv(TAB / "pr_language_ai.csv")
    print(r.to_string())
    h = m[(m.grp == "human")].pivot(index="ym", columns="lang", values="pct")
    print(h.loc[["2021-06", "2022-06", "2023-06", "2024-06", "2025-06", "2025-09"]].round(1).T.to_string())


def granularity() -> None:
    p = events(["actor_class", "push_size", "push_distinct_size"], (pc.field("type") == "PushEvent"))
    p = p[p.actor_class == "human"]
    g1 = p.groupby("ym").agg(pushes=("push_size", "size"), push_mean=("push_size", "mean"),
                             push_single_pct=("push_size", lambda s: 100 * (s == 1).mean()),
                             push_ge10_pct=("push_size", lambda s: 100 * (s >= 10).mean()))
    c = events(["pr_author_class", "pr_branch_tool", "pr_merged", "pr_commits", "pr_additions", "pr_deletions"],
               (pc.field("type") == "PullRequestEvent") & (pc.field("action") == "closed"))
    c = c[(c.pr_author_class == "human") & c.pr_branch_tool.isna() & (c.pr_merged == True)]  # noqa: E712
    c["lines"] = c.pr_additions + c.pr_deletions
    g2 = c.groupby("ym").agg(merged_prs=("lines", "size"), pr_commits_median=("pr_commits", "median"),
                             pr_single_commit_pct=("pr_commits", lambda s: 100 * (s == 1).mean()),
                             pr_lines_median=("lines", "median"))
    g = g1.join(g2).round(3).reset_index()
    g.to_csv(TAB / "granularity_monthly.csv", index=False)
    print(g[g.ym.str.endswith(("-01", "-06"))].to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("language", "granularity"))
    {"language": language, "granularity": granularity}[ap.parse_args().step]()


if __name__ == "__main__":
    main()
