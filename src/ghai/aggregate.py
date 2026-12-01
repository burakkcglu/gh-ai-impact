"""Aylık metrikler.

Kullanım: python -m ghai.aggregate [--parquet data/parquet] [--out results/tables]
Çıktı: monthly_counts.csv (Oca 2021 – Nis 2025), monthly_ratios.csv, monthly_ai.csv (Eyl 2025'e kadar),
milestone_before_after.csv (±6 ay ortalamaları, yalnız doğrulanmış tarihler)
"""
from __future__ import annotations

import argparse
from pathlib import Path
from statistics import mean
from typing import Any

from pyspark.sql import DataFrame, functions as F

from . import signals
from .etl import spark_session
from .full_check import write
from .sampling import ROOT, load_config


EXCL = set(load_config().get("exclude_months_absolute", []))


def month_col():
    """yyyy-MM metni (SparkContext açıldıktan sonra çağrılmalı)."""
    return F.concat(F.col("year"), F.lit("-"), F.lpad(F.col("month").cast("string"), 2, "0"))


b = lambda cond: F.sum(F.expr(f"cast({cond} as int)"))  # noqa: E731


def rows_of(df: DataFrame) -> list[dict[str, Any]]:
    return [r.asDict() for r in df.collect()]


def counts(ev: DataFrame, last: str) -> list[dict[str, Any]]:
    out = []
    for scope, cond in (("all", "true"), ("human", "actor_class = 'human'")):
        g = ev.filter(cond).groupBy("m").agg(
            b("type = 'PushEvent'").alias("pushes"),
            F.sum("push_commits_capped").alias("commits_capped"),
            F.sum("push_size").alias("commits_raw_size"),
            b("type = 'PullRequestEvent' and action = 'opened'").alias("prs_opened"),
            b("type = 'CreateEvent' and ref_type = 'repository'").alias("new_repos"))
        out += [{"month": r["m"], "scope": scope, **{k: v for k, v in r.items() if k != "m"}} for r in rows_of(g) if r["m"] <= last and r["m"] not in EXCL]
    return sorted(out, key=lambda r: (r["scope"], r["month"]))


def ratios(ev: DataFrame, last: str) -> list[dict[str, Any]]:
    pr = ev.filter("type = 'PullRequestEvent' and action = 'closed'").withColumn(
        "open_h", (F.col("pr_closed_at").cast("long") - F.col("pr_created_at").cast("long")) / 3600)
    out = []
    for g_name, cond in (("all", "true"), ("human", "pr_author_class = 'human'"),
                         ("automation", "pr_author_class in ('automation','other_bot')"),
                         ("ai_agent", "pr_author_class = 'ai_agent' or pr_branch_tool is not null")):
        g = pr.filter(cond).groupBy("m").agg(
            F.count("*").alias("closed"), b("pr_merged").alias("merged"),
            F.percentile_approx(F.expr("pr_additions + pr_deletions"), 0.5).alias("median_pr_lines"),
            F.percentile_approx("open_h", 0.5).alias("median_open_hours"))
        for r in rows_of(g):
            if r["m"] <= last:
                out.append({"month": r["m"], "group": g_name, "closed": r["closed"], "merged": r["merged"],
                            "merge_rate_pct": round(100 * r["merged"] / r["closed"], 2),
                            "median_pr_lines": r["median_pr_lines"],
                            "median_open_hours": round(r["median_open_hours"], 3)})
    return sorted(out, key=lambda r: (r["group"], r["month"]))


def ai_shares(ev: DataFrame, co: DataFrame, last: str) -> list[dict[str, Any]]:
    tools = list(signals.load("ai_signatures.yaml")["commit_message"])
    cond_author = "ai_author_tool is not null"
    c = co.filter("is_distinct").groupBy("m").agg(
        F.count("*").alias("commits"), b("actor_class = 'automation' or actor_class = 'other_bot'").alias("commits_bot_actor"),
        b("ai_any").alias("trailer"), b(f"ai_any or {cond_author}").alias("trailer_or_author"),
        *[b(f"ai_{t}").alias(f"trailer_{t}") for t in tools])
    p = ev.filter("type = 'PullRequestEvent' and action = 'opened'").groupBy("m").agg(
        F.count("*").alias("prs_opened"), b("pr_branch_tool is not null").alias("pr_branch"),
        b("pr_agent_login_tool is not null").alias("pr_login"),
        b("pr_branch_tool is not null or pr_agent_login_tool is not null").alias("pr_agent_any"),
        *[b(f"coalesce(pr_branch_tool, pr_agent_login_tool) = '{t}'").alias(f"pr_{t}")
          for t in ("codex", "copilot", "cursor", "claude", "devin", "jules")])
    pm = {r["m"]: r for r in rows_of(p)}
    out = []
    for r in rows_of(c):
        if r["m"] > last or r["m"] not in pm:
            continue
        q = pm[r["m"]]
        out.append({"month": r["m"], **{k: v or 0 for k, v in r.items() if k != "m"},
                    "trailer_pct": round(100 * r["trailer"] / r["commits"], 4),
                    "trailer_or_author_pct": round(100 * r["trailer_or_author"] / r["commits"], 4),
                    **{k: v or 0 for k, v in q.items() if k != "m"},
                    "pr_agent_pct": round(100 * q["pr_agent_any"] / q["prs_opened"], 4)})
    return sorted(out, key=lambda r: r["month"])


def before_after(cnt: list, rat: list, ai: list, out: Path) -> None:
    series = {
        "pushes_human": {r["month"]: r["pushes"] for r in cnt if r["scope"] == "human"},
        "prs_opened_human": {r["month"]: r["prs_opened"] for r in cnt if r["scope"] == "human"},
        "new_repos_human": {r["month"]: r["new_repos"] for r in cnt if r["scope"] == "human"},
        "merge_rate_human_pct": {r["month"]: r["merge_rate_pct"] for r in rat if r["group"] == "human"},
        "trailer_pct": {r["month"]: r["trailer_pct"] for r in ai},
        "pr_agent_pct": {r["month"]: r["pr_agent_pct"] for r in ai},
    }
    def shift(m: str, k: int) -> str:
        y, mo = map(int, m.split("-"))
        n = y * 12 + mo - 1 + k
        return f"{n // 12}-{n % 12 + 1:02d}"
    rows = []
    for ms in signals.load("milestones.yaml")["milestones"]:
        if not ms["verified"] or not ms["date"]:
            continue
        m0 = ms["date"][:7]
        for name, s in series.items():
            pre, post = [s.get(shift(m0, -k)) for k in range(1, 7)], [s.get(shift(m0, k)) for k in range(1, 7)]
            pre_ok, post_ok = [v for v in pre if v is not None], [v for v in post if v is not None]
            if len(pre_ok) == 6 and len(post_ok) == 6:  # eksik pencere yazılmaz
                a, z = mean(pre_ok), mean(post_ok)
                rows.append({"milestone": ms["label"], "month": m0, "metric": name, "pre6_mean": round(a, 3),
                             "post6_mean": round(z, 3), "change_pct": round(100 * (z / a - 1), 1) if a else ""})
    write(out, "milestone_before_after.csv", rows or [{"milestone": "", "month": "", "metric": "", "pre6_mean": "", "post6_mean": "", "change_pct": ""}])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, default=ROOT / "data" / "parquet")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "tables")
    args = ap.parse_args()
    cfg = load_config()
    spark = spark_session("local[*]", "ghai-aggregate")
    ev = spark.read.parquet(str(args.parquet / "events")).withColumn("m", month_col())
    co = spark.read.parquet(str(args.parquet / "commits")).withColumn("m", month_col())
    # Regex'ler ETL'den sonra daraltıldıysa bayraklar mesajdan yeniden üretilir.
    for name, c in signals.commit_flags(F.col("message")).items():
        co = co.withColumn(name, c)
    cnt = counts(ev, cfg["report_windows"]["absolute_end"])
    rat = ratios(ev, cfg["report_windows"]["ratio_end"])
    ai = ai_shares(ev, co, cfg["report_windows"]["ratio_end"])
    write(args.out, "monthly_counts.csv", cnt)
    write(args.out, "monthly_ratios.csv", rat)
    write(args.out, "monthly_ai.csv", ai)
    before_after(cnt, rat, ai, args.out)
    spark.stop()


if __name__ == "__main__":
    main()
