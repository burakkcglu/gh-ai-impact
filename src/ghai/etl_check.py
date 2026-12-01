"""ETL doğrulaması: satır sayıları (schema_check ile), null oranları, 20 rastgele satırın ham JSON ile karşılaştırması.

Kullanım: python -m ghai.etl_check --parquet data/parquet_samples --raw data/samples
Çıktı: results/tables/etl_rowcount_check.csv, etl_null_rates.csv, etl_row_check.csv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from pathlib import Path

from pyspark.sql import Window, functions as F

from .etl import spark_session
from .schema_check import TABLES, _write

TYPE_COLS = {"PushEvent": "push", "PullRequestEvent": "pull_request", "CreateEvent": "create", "IssuesEvent": "issues"}


def raw_projection(ev: dict) -> dict:
    p, pr = ev["payload"], ev["payload"].get("pull_request") or {}
    return {
        "type": ev["type"], "created_at": ev["created_at"], "actor": ev["actor"]["login"], "repo": ev["repo"]["name"],
        "action": p.get("action"), "ref_type": p.get("ref_type"), "push_size": p.get("size"),
        "push_distinct_size": p.get("distinct_size"),
        "push_commits_capped": min(p["distinct_size"], 1000) if p.get("distinct_size") is not None else None,
        "commits_listed": len(p["commits"]) if isinstance(p.get("commits"), list) else None,
        "pr_merged": pr.get("merged"), "pr_additions": pr.get("additions"), "pr_deletions": pr.get("deletions"),
        "pr_created_at": pr.get("created_at"), "pr_closed_at": pr.get("closed_at"),
        "pr_author": (pr.get("user") or {}).get("login"), "pr_head_ref": (pr.get("head") or {}).get("ref"),
        "pr_language": ((pr.get("base") or {}).get("repo") or {}).get("language"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, required=True)
    ap.add_argument("--raw", type=Path, required=True)
    args = ap.parse_args()
    spark = spark_session("local[*]", "ghai-etl-check")
    ev = spark.read.parquet(str(args.parquet / "events"))
    ev = ev.withColumn("file", F.concat(F.date_format("created_at", "yyyy-MM-dd"), F.lit("-"), F.hour("created_at")))

    got = {(r["file"], r["type"]): r["count"] for r in ev.groupBy("file", "type").count().collect()}
    rows = []
    with open(TABLES / "data_sizes.csv") as fh:
        for r in csv.DictReader(fh):
            for t, col in TYPE_COLS.items():
                n = got.get((r["file"], t), 0)
                rows.append({"file": r["file"], "type": t, "raw_count": int(r[col]), "parquet_count": n,
                             "match": int(r[col]) == n})
    _write("etl_rowcount_check.csv", rows)
    print("satır sayısı uyuşmayan:", [r for r in rows if not r["match"]])

    nulls = []
    for t, cols in {
        "PushEvent": ["push_size", "push_distinct_size", "commits_listed"],
        "PullRequestEvent": ["pr_merged", "pr_additions", "pr_author", "pr_head_ref", "pr_language"],
        "CreateEvent": ["ref_type"], "IssuesEvent": ["action"],
    }.items():
        agg = ev.filter(F.col("type") == t).groupBy("file").agg(
            F.count("*").alias("n"), *[F.sum(F.col(c).isNull().cast("int")).alias(c) for c in cols])
        for r in agg.collect():
            nulls += [{"file": r["file"], "type": t, "column": c, "null_pct": round(100 * r[c] / r["n"], 2)} for c in cols]
    for c in ["created_at", "actor", "actor_class", "repo"]:
        nulls.append({"file": "ALL", "type": "ALL", "column": c, "null_pct": round(100 * ev.filter(F.col(c).isNull()).count() / ev.count(), 4)})
    dup = ev.count() - ev.select("event_id").distinct().count()
    nulls.append({"file": "ALL", "type": "ALL", "column": "duplicate_event_ids", "null_pct": dup})
    _write("etl_null_rates.csv", sorted(nulls, key=lambda r: (r["file"], r["type"])))
    print("tekrarlanan event_id:", dup)

    # Zamanlar Spark içinde UTC metne çevrilir: collect() datetime'ı makinenin yerel saatine çevirir.
    txt = ev
    for c in ("created_at", "pr_created_at", "pr_closed_at"):
        txt = txt.withColumn(c, F.date_format(c, "yyyy-MM-dd'T'HH:mm:ss'Z'"))
    w = Window.partitionBy("type").orderBy(F.rand(seed=411))
    picked = txt.withColumn("rn", F.row_number().over(w)).filter("rn <= 5").collect()
    want = {r["event_id"]: r for r in picked}
    files = {r["file"] for r in picked}
    checks = []
    for f in sorted(files):
        with gzip.open(args.raw / f"{f}.json.gz", "rt") as fh:
            for line in fh:
                e = json.loads(line)
                r = want.get(e["id"])
                if r is None or r["file"] != f:
                    continue
                exp = raw_projection(e)
                bad = [k for k, v in exp.items() if r[k] != v]
                checks.append({"event_id": e["id"], "file": f, "type": e["type"], "fields": len(exp), "mismatch": ";".join(bad)})
    _write("etl_row_check.csv", checks)
    print(f"{len(checks)}/20 satır bulundu, uyuşmazlık: {[c for c in checks if c['mismatch']]}")
    spark.stop()


if __name__ == "__main__":
    main()
