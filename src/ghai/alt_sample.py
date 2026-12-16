"""İkinci örnekleme kuralı: oranlar örnekleme gününe ve saatine duyarlı mı?

Ana örneklem: her ayın 2. Çarşambası 12–17 UTC. İkinci kural (configs/sampling.yaml alt_sample): seçili 12 ayda
4. Pazartesi 0–5 UTC. Gün ve saat birlikte değişiyor; fark "kural farkı" olarak okunur, gün ve saat ayrıştırılamaz.

Adımlar (ham veri data/raw_alt, ara veri data/parquet_alt; ikisi de git dışı):
  etl       ghai.etl run -> data/parquet_alt/{events,commits} (log: results/logs/etl_log.csv, label alt_sample)
  reviews   ghai.review_bots.extract -> data/parquet_alt/reviews
  repomonth ghai.robustness.extract -> data/parquet_alt/repo_month
  compare   aynı 12 ay için iki örneklemde oranlar ve repo düzeyinde bootstrap %95 aralıkları; ayrıca ghai.aggregate
            ölçüleri (insan PR'larında medyan satır ve açık kalma süresi, otomasyon push payı, trailer veya yazar).
            -> results/tables/alt_sample_compare.csv
  summary   ölçü başına eğilim uyumu -> results/tables/alt_sample_summary.csv
Kullanım: python -m ghai.alt_sample {etl,reviews,repomonth,compare,summary}
"""
from __future__ import annotations

import argparse
import glob

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

from .robustness import METRICS, SEED, boot
from .sampling import ROOT, load_config

ALT = ROOT / "data" / "parquet_alt"
MAIN = ROOT / "data" / "parquet"
TAB = ROOT / "results" / "tables"


def months() -> list[str]:
    return load_config()["alt_sample"]["months"]


def etl() -> None:
    import csv
    import json

    from .etl import LOG, run, spark_session
    paths = sorted(glob.glob(str(ROOT / "data/raw_alt/*/*/*.json.gz")))
    spark = spark_session("local[12]")
    row = {"label": "alt_sample", "master": "local[12]", "spark": spark.version}
    row |= run(spark, paths, ALT, load_config()["push_commit_cap"])
    spark.stop()
    with open(LOG, "a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=list(row)).writerow(row)
    print(json.dumps(row))


def reviews() -> None:
    from .review_bots import extract
    extract("local[12]", ("data/raw_alt/*/*/*.json.gz",), ALT / "reviews")


def repomonth() -> None:
    from .robustness import extract
    extract(ALT, ALT / "repo_month")


def agg_metrics(p) -> pd.DataFrame:
    """ghai.aggregate tanımlarıyla, bootstrap'sız ek ölçüler (ay başına)."""
    from pyspark.sql import functions as F

    from . import signals
    from .aggregate import ai_shares, month_col, ratios
    from .etl import spark_session
    spark = spark_session("local[12]", "ghai-alt-compare")
    ev = spark.read.parquet(str(p / "events")).withColumn("m", month_col()).filter(F.col("m").isin(months()))
    co = spark.read.parquet(str(p / "commits")).withColumn("m", month_col()).filter(F.col("m").isin(months()))
    for name, c in signals.commit_flags(F.col("message")).items():
        co = co.withColumn(name, c)
    rows = []
    for r in ratios(ev, "9999-12"):
        if r["group"] == "human":
            rows += [{"month": r["month"], "metric": "median_pr_lines_human", "value": r["median_pr_lines"]},
                     {"month": r["month"], "metric": "median_open_hours_human", "value": r["median_open_hours"]}]
    for r in ai_shares(ev, co, "9999-12"):
        rows.append({"month": r["month"], "metric": "trailer_or_author_pct", "value": r["trailer_or_author_pct"]})
    push = ev.filter("type = 'PushEvent'").groupBy("m").agg(
        F.avg(F.expr("cast(actor_class in ('automation', 'other_bot') as double)")).alias("bot"))
    rows += [{"month": r["m"], "metric": "bot_push_pct", "value": round(100 * r["bot"], 3)} for r in push.collect()]
    spark.stop()
    return pd.DataFrame(rows)


def compare() -> None:
    rng = np.random.default_rng(SEED)
    rows = []
    for name, p in (("main", MAIN), ("alt", ALT)):
        srcs = {k: ds.dataset(p / "repo_month" / k, format="parquet", partitioning="hive").to_table().to_pandas()
                for k in ("gharchive", "reviews")}
        for metric, (num, den) in METRICS.items():
            d = srcs["reviews" if metric == "ai_review_pct" else "gharchive"]
            d = d[d[den] > 0]
            for m in months():
                g = d[d.m.astype(str) == m]
                if g[den].sum() == 0:
                    continue
                est, lo, hi = boot(g[num].to_numpy(float), g[den].to_numpy(float), rng)
                rows.append({"sample": name, "metric": metric, "month": m, "value": round(est, 4),
                             "ci95_low": round(lo, 4), "ci95_high": round(hi, 4), "denominator": int(g[den].sum())})
        rows += [{"sample": name, **r} for r in agg_metrics(p).to_dict("records")]
    d = pd.DataFrame(rows)
    w = d.pivot_table(index=["metric", "month"], columns="sample",
                      values=["value", "ci95_low", "ci95_high", "denominator"], aggfunc="first")
    w.columns = [f"{s}_{v}" for v, s in w.columns]
    w = w.reset_index()
    w["diff"] = (w.alt_value - w.main_value).round(4)
    w["ci_overlap"] = (~((w.alt_ci95_low > w.main_ci95_high) | (w.main_ci95_low > w.alt_ci95_high))).astype(object)
    w.loc[w.main_ci95_low.isna(), "ci_overlap"] = pd.NA
    cols = ["metric", "month", "main_value", "main_ci95_low", "main_ci95_high", "alt_value", "alt_ci95_low",
            "alt_ci95_high", "diff", "ci_overlap", "main_denominator", "alt_denominator"]
    w[cols].to_csv(TAB / "alt_sample_compare.csv", index=False)
    print(w[["metric", "month", "main_value", "alt_value", "diff", "ci_overlap"]].to_string(index=False))


def summary() -> None:
    """Ölçü başına iki örneklemin eğilim uyumu: sıra korelasyonu (Spearman, sıralar üzerinde Pearson), medyan fark,
    ilk ve son ay değerleri, bootstrap aralığı çakışmayan ay sayısı. -> results/tables/alt_sample_summary.csv"""
    w = pd.read_csv(TAB / "alt_sample_compare.csv")
    rows = []
    for m, g in w.groupby("metric"):
        g = g.dropna(subset=["main_value", "alt_value"]).sort_values("month")
        sp = g.main_value.rank().corr(g.alt_value.rank()) if g.main_value.nunique() > 1 else float("nan")
        rows.append({"metric": m, "months": len(g), "spearman": round(sp, 3),
                     "median_diff": round(g["diff"].median(), 3),
                     "main_first": g.main_value.iloc[0], "main_last": g.main_value.iloc[-1],
                     "alt_first": g.alt_value.iloc[0], "alt_last": g.alt_value.iloc[-1],
                     "ci_nonoverlap_months": int((g.ci_overlap.astype(str) == "False").sum())
                     if g.ci_overlap.notna().any() else None})
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "alt_sample_summary.csv", index=False)
    print(out.to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("etl", "reviews", "repomonth", "compare", "summary"))
    {"etl": etl, "reviews": reviews, "repomonth": repomonth, "compare": compare,
     "summary": summary}[ap.parse_args().step]()


if __name__ == "__main__":
    main()
