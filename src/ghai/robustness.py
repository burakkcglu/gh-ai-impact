"""Rapor sağlamlığı: repo düzeyinde bootstrap güven aralıkları ve placebo milestone'lar.

extract  Spark: ay × repo düzeyinde pay ve paydalar -> data/parquet/repo_month (git dışı).
         Tanımlar ghai.aggregate ile aynı (commit bayrakları mesajdan yeniden üretilir; ajan PR = hesap veya dal öneki).
         Review payı: data/parquet/reviews (ghai.review_bots), repo_id ile.
ci       Her ay için repo düzeyinde Poisson bootstrap (B = 500, tohum 411): repolar ağırlık ~ Poisson(1) ile yeniden
         örneklenir, oran = Σ w·pay / Σ w·payda. Aynı repodaki commit/PR'lar bağımsız olmadığı için repo düzeyinde.
         -> results/tables/bootstrap_ci.csv (metric, month, estimate, ci95_low, ci95_high, repos)
placebo  monthly_counts.csv, monthly_ratios.csv, monthly_ai.csv, review_share_monthly.csv serilerinde ±6 ay farkı
         serideki her uygun ay için (placebo tarihleri) hesaplanır: sayılarda % değişim, oranlarda yüzde puan farkı.
         Doğrulanmış milestone'ların farkı bu dağılımda kaçıncı yüzdelikte? -> results/tables/placebo_milestones.csv
         Not: placebo dağılımı serinin genel eğilimini de içerir; yüksek yüzdelik "o ay olağandışı bir artış var"
         demektir, nedensellik değil. Aylar birbirinden bağımsız değil (pencereler örtüşüyor).
Kullanım: python -m ghai.robustness {extract,ci,placebo}
"""
from __future__ import annotations

import argparse
from statistics import mean

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

from . import signals
from .sampling import ROOT, load_config

TAB = ROOT / "results" / "tables"
RM = ROOT / "data" / "parquet" / "repo_month"
B, SEED = 500, 411
METRICS = {  # metric: (pay sütunu, payda sütunu, son ay anahtarı)
    "trailer_pct": ("ai_commits", "commits"),
    "pr_agent_pct": ("agent_prs", "prs_opened"),
    "merge_rate_human_pct": ("merged_human", "closed_human"),
    "merge_rate_agent_pct": ("merged_agent", "closed_agent"),
    "ai_review_pct": ("ai_reviewed_prs", "reviewed_prs"),
}


def extract(p=ROOT / "data" / "parquet", rm=RM) -> None:
    """p: ETL çıktısı (events, commits, reviews); rm: repo × ay tablolarının yazılacağı klasör."""
    from pyspark.sql import functions as F

    from .aggregate import month_col
    from .etl import spark_session
    spark = spark_session("local[12]", "ghai-robustness")
    ev = spark.read.parquet(str(p / "events")).withColumn("m", month_col())
    co = spark.read.parquet(str(p / "commits")).withColumn("m", month_col())
    for name, c in signals.commit_flags(F.col("message")).items():
        co = co.withColumn(name, c)
    i = lambda cond: F.sum(F.expr(f"cast({cond} as int)"))  # noqa: E731
    c = co.filter("is_distinct").groupBy("m", "repo").agg(F.count("*").alias("commits"), i("ai_any").alias("ai_commits"))
    o = ev.filter("type = 'PullRequestEvent' and action = 'opened'").groupBy("m", "repo").agg(
        F.count("*").alias("prs_opened"), i("pr_branch_tool is not null or pr_agent_login_tool is not null").alias("agent_prs"))
    agent = "(pr_author_class = 'ai_agent' or pr_branch_tool is not null)"
    k = ev.filter("type = 'PullRequestEvent' and action = 'closed'").groupBy("m", "repo").agg(
        i("pr_author_class = 'human'").alias("closed_human"), i("pr_author_class = 'human' and pr_merged").alias("merged_human"),
        i(agent).alias("closed_agent"), i(f"{agent} and pr_merged").alias("merged_agent"))
    df = c.join(o, ["m", "repo"], "full").join(k, ["m", "repo"], "full").fillna(0)
    df.write.mode("overwrite").partitionBy("m").parquet(str(rm / "gharchive"))
    # review: repo_id düzeyinde (reviews tablosunda repo adı yok)
    cfg = __import__("yaml").safe_load((ROOT / "configs" / "review_bots.yaml").read_text())
    ai = [n.lower() for ns in cfg["ai_review"].values() for n in ns]
    rv = (spark.read.parquet(str(p / "reviews"))
          .filter(F.col("type").isin("PullRequestReviewEvent", "PullRequestReviewCommentEvent"))
          .withColumn("pr", F.concat_ws("#", "repo_id", "pr_number"))
          .withColumn("is_ai", F.lower("actor").isin(ai)))
    r = rv.groupBy("month", "repo_id").agg(F.countDistinct("pr").alias("reviewed_prs"),
                                           F.countDistinct(F.when(F.col("is_ai"), F.col("pr"))).alias("ai_reviewed_prs"))
    r.withColumnRenamed("month", "m").write.mode("overwrite").partitionBy("m").parquet(str(rm / "reviews"))
    spark.stop()
    print("extract ok")


def boot(x: np.ndarray, y: np.ndarray, rng: np.random.Generator) -> tuple[float, float, float]:
    """Oran Σx/Σy (yüzde) ve repo düzeyinde Poisson bootstrap %95 aralığı."""
    w = rng.poisson(1.0, size=(B, len(x)))
    bs = 100 * (w @ x) / np.maximum(w @ y, 1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return 100 * x.sum() / y.sum(), float(lo), float(hi)


def ci() -> None:
    cfg = load_config()["report_windows"]
    rng = np.random.default_rng(SEED)
    rows = []
    srcs = {"gharchive": ds.dataset(RM / "gharchive", format="parquet", partitioning="hive").to_table().to_pandas(),
            "reviews": ds.dataset(RM / "reviews", format="parquet", partitioning="hive").to_table().to_pandas()}
    for metric, (num, den) in METRICS.items():
        d = srcs["reviews" if metric == "ai_review_pct" else "gharchive"]
        end = "2026-02" if metric == "ai_review_pct" else cfg["ratio_end"]
        for m, g in d[d[den] > 0].groupby("m"):
            m = str(m)
            if m > end:
                continue
            x, y = g[num].to_numpy(float), g[den].to_numpy(float)
            est, lo, hi = boot(x, y, rng)
            rows.append({"metric": metric, "month": m, "estimate": round(est, 4), "ci95_low": round(lo, 4),
                         "ci95_high": round(hi, 4), "repos": len(x), "numerator": int(x.sum()), "denominator": int(y.sum())})
    out = pd.DataFrame(rows).sort_values(["metric", "month"])
    out.to_csv(TAB / "bootstrap_ci.csv", index=False)
    show = out[out.month.isin(["2023-06", "2024-06", "2025-01", "2025-06", "2025-09", "2026-02"])]
    print(show.to_string(index=False))


def shift(m: str, k: int) -> str:
    y, mo = map(int, m.split("-"))
    n = y * 12 + mo - 1 + k
    return f"{n // 12}-{n % 12 + 1:02d}"


def placebo() -> None:
    cnt = pd.read_csv(TAB / "monthly_counts.csv")
    rat = pd.read_csv(TAB / "monthly_ratios.csv")
    ai = pd.read_csv(TAB / "monthly_ai.csv")
    rv = pd.read_csv(TAB / "review_share_monthly.csv")
    h = cnt[cnt.scope == "human"].set_index("month")
    series = {  # ad: (seri, tür)
        "pushes_human": (h.pushes, "pct"), "prs_opened_human": (h.prs_opened, "pct"), "new_repos_human": (h.new_repos, "pct"),
        "merge_rate_human_pct": (rat[rat.group == "human"].set_index("month").merge_rate_pct, "pp"),
        "trailer_pct": (ai.set_index("month").trailer_pct, "pp"),
        "pr_agent_pct": (ai.set_index("month").pr_agent_pct, "pp"),
        "ai_review_pct": (rv[rv.month <= "2025-09"].set_index("month").ai_pr_pct, "pp"),
    }
    ms = [m for m in signals.load("milestones.yaml")["milestones"] if m["verified"] and m["date"]]

    def diff(s: pd.Series, m0: str, kind: str) -> float | None:
        pre = [s.get(shift(m0, -k)) for k in range(1, 7)]
        post = [s.get(shift(m0, k)) for k in range(1, 7)]
        if any(v is None or pd.isna(v) for v in pre + post):
            return None
        a, z = mean(pre), mean(post)
        if kind == "pct":
            return 100 * (z / a - 1) if a else None
        return z - a

    rows = []
    for name, (s, kind) in series.items():
        s = s.to_dict()
        plac = {m: diff(s, m, kind) for m in s}
        plac = {m: v for m, v in plac.items() if v is not None}
        vals = np.array(list(plac.values()))
        for mo in ms:
            m0 = mo["date"][:7]
            v = diff(s, m0, kind)
            if v is None:
                continue
            rows.append({"metric": name, "kind": kind, "milestone": mo["label"], "month": m0, "change": round(v, 3),
                         "placebo_n": len(vals), "placebo_p05": round(float(np.percentile(vals, 5)), 3),
                         "placebo_median": round(float(np.median(vals)), 3),
                         "placebo_p95": round(float(np.percentile(vals, 95)), 3),
                         "percentile": round(100 * float((vals < v).mean() + 0.5 * (vals == v).mean()), 1)})
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "placebo_milestones.csv", index=False)
    print(out.to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("extract", "ci", "placebo"))
    {"extract": extract, "ci": ci, "placebo": placebo}[ap.parse_args().step]()


if __name__ == "__main__":
    main()
