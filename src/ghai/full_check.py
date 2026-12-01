"""Tam Parquet kontrolleri: ay/saat kapsamı, null oranları, tekrar id, araç öncesi placebo.

Kullanım: python -m ghai.full_check [--parquet data/parquet] [--out results/tables]
Çıktı: full_coverage.csv, full_null_rates.csv, signal_placebo.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

from pyspark.sql import functions as F

from . import signals
from .etl import spark_session
from .sampling import ROOT, load_config, sample_list

TYPES = ("PushEvent", "PullRequestEvent", "CreateEvent", "IssuesEvent")
# Ajan ürünleri bu tarihten sonra çıktı; öncesindeki işaretler yanlış pozitif adayıdır.
PLACEBO_BEFORE = "2022-11-01"


def write(out: Path, name: str, rows: list[dict[str, Any]]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with open(out / name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, default=ROOT / "data" / "parquet")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "tables")
    args = ap.parse_args()
    spark = spark_session("local[*]", "ghai-full-check")
    ev = spark.read.parquet(str(args.parquet / "events"))
    co = spark.read.parquet(str(args.parquet / "commits"))
    ev = ev.withColumn("file", F.concat(F.date_format("created_at", "yyyy-MM-dd"), F.lit("-"), F.hour("created_at")))

    per = {r["file"]: r for r in ev.groupBy("file").agg(
        F.count("*").alias("events"), *[F.sum((F.col("type") == t).cast("int")).alias(t) for t in TYPES]).collect()}
    want = [s.key for s in sample_list(load_config())]
    rows = [{"file": k, "events": per[k]["events"] if k in per else 0,
             **{t: per[k][t] if k in per else 0 for t in TYPES}} for k in want]
    write(args.out, "full_coverage.csv", rows)
    med = sorted(r["events"] for r in rows)[len(rows) // 2]
    print("eksik dosya:", [r["file"] for r in rows if r["events"] == 0][:10])
    print("medyan olay/dosya:", med, "| medyanın %40'ından düşük:",
          [(r["file"], r["events"]) for r in rows if 0 < r["events"] < 0.4 * med])
    print("örneklem dışı saatler:", [(k, per[k]["events"]) for k in sorted(set(per) - set(want))][:10])

    total = ev.count()
    print("olay satırı:", total, "| tekrar id:", total - ev.select("event_id").distinct().count(),
          "| commit satırı:", co.count())

    nulls: list[dict[str, Any]] = []
    for t, cols in {
        "PushEvent": ["push_size", "push_distinct_size", "commits_listed"],
        "PullRequestEvent": ["pr_merged", "pr_additions", "pr_author", "pr_head_ref", "pr_language"],
        "CreateEvent": ["ref_type"], "IssuesEvent": ["action"],
    }.items():
        for r in ev.filter(F.col("type") == t).groupBy("year", "month").agg(
                F.count("*").alias("n"), *[F.sum(F.col(c).isNull().cast("int")).alias(c) for c in cols]).collect():
            nulls += [{"month": f"{r['year']}-{r['month']:02d}", "type": t, "column": c,
                       "null_pct": round(100 * r[c] / r["n"], 2)} for c in cols]
    nulls.sort(key=lambda r: (r["month"], r["type"], r["column"]))
    write(args.out, "full_null_rates.csv", nulls)
    print("null > %1 (pr_language hariç):", [n for n in nulls if n["null_pct"] > 1 and n["column"] != "pr_language"][:10])

    tools = list(signals.load("ai_signatures.yaml")["commit_message"])
    for name, c in signals.commit_flags(F.col("message")).items():
        co = co.withColumn(name, c)
    pre = co.filter((F.col("created_at") < PLACEBO_BEFORE) & F.col("is_distinct"))
    agg = pre.agg(F.count("*").alias("n"), *[F.sum(F.col(f"ai_{t}").cast("int")).alias(t) for t in tools],
                  F.sum(F.expr("cast(ai_author_tool is not null as int)")).alias("author_signal")).first()
    plc = [{"period": f"< {PLACEBO_BEFORE}", "signal": t, "unit": "commit", "total": agg["n"], "flagged": agg[t] or 0}
           for t in [*tools, "author_signal"]]
    pr = ev.filter((F.col("created_at") < PLACEBO_BEFORE) & (F.col("type") == "PullRequestEvent")
                   & (F.col("action") == "opened"))
    pa = pr.agg(F.count("*").alias("n"), F.sum(F.expr("cast(pr_branch_tool is not null as int)")).alias("b"),
                F.sum(F.expr("cast(pr_agent_login_tool is not null as int)")).alias("l")).first()
    plc += [{"period": f"< {PLACEBO_BEFORE}", "signal": name, "unit": "pr_opened", "total": pa["n"], "flagged": pa[key] or 0}
            for name, key in (("pr_branch_prefix", "b"), ("pr_agent_login", "l"))]
    write(args.out, "signal_placebo.csv", plc)
    for r in plc:
        print("placebo", r["signal"], r["flagged"], "/", r["total"])
    spark.stop()


if __name__ == "__main__":
    main()
