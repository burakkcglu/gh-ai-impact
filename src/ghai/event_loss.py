"""24 Mayıs 2025 olay kaybı: ne kadar, hangi olay tiplerinde?

ids     Spark, ham dosyalar (data/raw + data/raw_ext, 432 saatlik dosya): dosya başına olay sayısı, olay tipi sayıları,
        en küçük ve en büyük olay id'si. GitHub olay id'leri artan sayılar; bir saatteki id aralığı o saatte
        oluşan tüm olayları (özel repolar dahil) kabaca sayar. capture = olay / (max_id − min_id + 1). Düzeyi anlamlı
        değil (özel olaylar paydada); zaman içindeki değişimi anlamlı. 2025-10-08 16:00'dan itibaren dosyalarda iki
        kopuk id dizisi var; capture o saatten sonra hesaplanmaz.
        -> results/tables/event_capture_hourly.csv
search  Search API aylık sayılar (2023-01 – 2026-11): açılan PR'lar, açılan issue'lar, oluşturulan repolar (fork hariç).
        -> results/tables/search_monthly_totals.csv
summary Ay başına: medyan capture; GH Archive örneğindeki sayının (6 saat) Search API aylık sayısına oranı, tip
        başına. Mayıs 2025 öncesi (2024-06 – 2025-05) medyana göre endeks. -> results/tables/event_loss_monthly.csv
Kullanım: python -m ghai.event_loss {ids,search,summary}
"""
from __future__ import annotations

import argparse
import csv
import subprocess

import pandas as pd

from .sampling import ROOT

TAB = ROOT / "results" / "tables"
ID_SCHEME_CHANGE = "2025-10-08-16"  # bu saatten itibaren dosyalarda iki kopuk id dizisi
TYPES = ["PushEvent", "PullRequestEvent", "IssuesEvent", "IssueCommentEvent", "CreateEvent", "WatchEvent",
         "ForkEvent", "DeleteEvent", "PullRequestReviewEvent", "PullRequestReviewCommentEvent", "ReleaseEvent"]


def ids() -> None:
    from pyspark.sql import functions as F
    from pyspark.sql.types import StringType, StructField, StructType

    from .etl import spark_session
    spark = spark_session("local[12]", "ghai-event-loss")
    sch = StructType([StructField("id", StringType()), StructField("type", StringType()),
                      StructField("payload", StructType([StructField("action", StringType()),
                                                         StructField("ref_type", StringType())]))])
    paths = [str(p) for d in ("raw", "raw_ext") for p in sorted((ROOT / "data" / d).rglob("*.json.gz"))]
    df = spark.read.schema(sch).json(paths).withColumn("file", F.regexp_extract(F.input_file_name(), r"([0-9-]+)\.json\.gz$", 1))
    i = lambda c: F.sum(F.expr(f"cast({c} as int)"))  # noqa: E731
    agg = df.groupBy("file").agg(
        F.count("*").alias("events"), F.min(F.col("id").cast("long")).alias("min_id"),
        F.max(F.col("id").cast("long")).alias("max_id"),
        i("type = 'PullRequestEvent' and payload.action = 'opened'").alias("pr_opened"),
        i("type = 'IssuesEvent' and payload.action = 'opened'").alias("issues_opened"),
        i("type = 'CreateEvent' and payload.ref_type = 'repository'").alias("repos_created"),
        *[i(f"type = '{t}'").alias(t) for t in TYPES]).toPandas()
    spark.stop()
    agg["capture"] = agg.events / (agg.max_id - agg.min_id + 1)
    agg["month"] = agg.file.str[:7]
    agg.sort_values("file").to_csv(TAB / "event_capture_hourly.csv", index=False)
    print(agg.groupby("month").capture.median().round(4).to_string())


def search() -> None:
    import requests

    from .search_probe import get, months
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                      "X-GitHub-Api-Version": "2022-11-28"})
    with open(TAB / "search_monthly_totals.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "prs", "issues", "repos", "incomplete"])
        w.writeheader()
        for mon, rng in months("2023-01", "2026-11"):
            p, q, r = get(s, "issues", f"is:pr created:{rng}"), get(s, "issues", f"is:issue created:{rng}"), \
                get(s, "repositories", f"created:{rng}")
            w.writerow({"month": mon, "prs": p["total_count"], "issues": q["total_count"], "repos": r["total_count"],
                        "incomplete": p["incomplete_results"] or q["incomplete_results"] or r["incomplete_results"]})
            fh.flush()
            print(mon, flush=True)


def summary() -> None:
    h = pd.read_csv(TAB / "event_capture_hourly.csv")
    h.loc[h.file >= ID_SCHEME_CHANGE, "capture"] = float("nan")  # iki ayrı id dizisi; aralık olay sayısı değil
    m = h.groupby("month").agg(files=("file", "size"), capture_median=("capture", "median"),
                               events=("events", "sum"), pr_opened=("pr_opened", "sum"),
                               issues_opened=("issues_opened", "sum"), repos_created=("repos_created", "sum"),
                               **{t: (t, "sum") for t in TYPES})
    s = pd.read_csv(TAB / "search_monthly_totals.csv").set_index("month")
    m = m.join(s)
    for a, b in (("pr_opened", "prs"), ("issues_opened", "issues"), ("repos_created", "repos")):
        m[f"{a}_per_search"] = m[a] / m[b]
    base = m.loc["2024-06":"2025-05"]
    cols = ["capture_median", "pr_opened_per_search", "issues_opened_per_search", "repos_created_per_search"]
    for c in cols:
        m[f"{c}_idx"] = (100 * m[c] / base[c].median()).round(1)  # medyan: issue serisinde spam patlamaları var
    for t in TYPES:
        m[f"{t}_share"] = (100 * m[t] / m.events).round(3)
    m.round(6).reset_index().to_csv(TAB / "event_loss_monthly.csv", index=False)
    print(m.loc["2024-01":, [f"{c}_idx" for c in cols]].to_string())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("ids", "search", "summary"))
    {"ids": ids, "search": search, "summary": summary}[ap.parse_args().step]()


if __name__ == "__main__":
    main()
