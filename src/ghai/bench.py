"""Local Spark deneyleri: partitions, shuffle, caching, cores. Her ayar 3 kez koşulur, medyan raporlanır.

Kullanım: python -m ghai.bench partitions|shuffle|caching|cores|pandas [--months 2024-01..2024-12 gibi sayı: 12]
Çıktı: results/bench/<deney>.csv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import platform
import statistics
import time
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Callable

import psutil
from pyspark import StorageLevel
from pyspark.sql import DataFrame, SparkSession, functions as F

from .etl import TYPES, build_events, read_raw
from .sampling import ROOT

BENCH = ROOT / "results" / "bench"
REPS = 3


def session(master: str, **conf: str) -> SparkSession:
    b = (SparkSession.builder.master(master).appName("ghai-bench").config("spark.driver.memory", "6g")
         .config("spark.sql.session.timeZone", "UTC").config("spark.ui.showConsoleProgress", "false"))
    for k, v in conf.items():
        b = b.config(k.replace("__", "."), v)
    return b.getOrCreate()


def shuffle_bytes(spark: SparkSession) -> tuple[int, int]:
    url = f"{spark.sparkContext.uiWebUrl}/api/v1/applications/{spark.sparkContext.applicationId}/stages"
    st = json.load(urllib.request.urlopen(url, timeout=10))
    return sum(s["shuffleReadBytes"] for s in st), sum(s["shuffleWriteBytes"] for s in st)


def write(name: str, rows: list[dict]) -> None:
    BENCH.mkdir(parents=True, exist_ok=True)
    with open(BENCH / f"{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def machine() -> dict[str, str]:
    return {"cpu": platform.processor() or "x86_64", "threads": str(psutil.cpu_count()),
            "ram_gb": str(round(psutil.virtual_memory().total / 1e9, 1)), "spark": __import__("pyspark").__version__}


def measure(spark: SparkSession | None, fn: Callable[[], object], warm: bool = True) -> dict[str, object]:
    if warm:
        fn()
    times, reads, writes = [], [], []
    for _ in range(REPS):
        r0 = shuffle_bytes(spark) if spark else (0, 0)
        t = time.time()
        fn()
        times.append(time.time() - t)
        r1 = shuffle_bytes(spark) if spark else (0, 0)
        reads.append(r1[0] - r0[0])
        writes.append(r1[1] - r0[1])
    return {"median_s": round(statistics.median(times), 2), "min_s": round(min(times), 2), "max_s": round(max(times), 2),
            "shuffle_read_mb": round(statistics.median(reads) / 1e6, 1), "shuffle_write_mb": round(statistics.median(writes) / 1e6, 1)}


def job(df: DataFrame) -> None:
    """Repo bazında gruplama + sıralama: shuffle içeren temsilî iş."""
    (df.groupBy("repo").agg(F.count("*").alias("n"), F.sum("push_commits_capped").alias("c"))
       .orderBy(F.desc("n")).limit(100).collect())


def parquet_months(spark: SparkSession, year: int) -> DataFrame:
    df = spark.read.parquet(str(ROOT / "data/parquet/events"))
    return df.filter(F.col("year") == year)


def partitions(year: int) -> None:
    spark = session("local[*]", spark__sql__adaptive__enabled="true")
    rows = []
    for p in (8, 32, 128, 512):
        df = parquet_months(spark, year).repartition(p)
        rows.append({"year": year, "repartition": p, **measure(spark, lambda: job(df)), **machine()})
        print(rows[-1], flush=True)
    write("partitions", rows)


def shuffle(year: int) -> None:
    rows = []
    for aqe in ("true", "false"):
        for sp in (50, 200, 800):
            spark = session("local[*]", spark__sql__adaptive__enabled=aqe, spark__sql__shuffle__partitions=str(sp))
            spark.conf.set("spark.sql.shuffle.partitions", sp)
            spark.conf.set("spark.sql.adaptive.enabled", aqe)
            df = parquet_months(spark, year)
            rows.append({"year": year, "aqe": aqe, "shuffle_partitions": sp, **measure(spark, lambda: job(df)), **machine()})
            print(rows[-1], flush=True)
    write("shuffle", rows)


def queries(df: DataFrame) -> None:
    df.groupBy("type").count().collect()
    df.groupBy("actor_class").count().collect()
    df.filter("type = 'PullRequestEvent'").groupBy("action").count().collect()
    df.groupBy("type").agg(F.sum("push_commits_capped")).collect()


def raw_files(month: str) -> list[str]:
    y, m = month.split("-")
    return sorted(str(p) for p in (ROOT / "data/raw" / y / m).glob("*.json.gz"))


def caching(month: str) -> None:
    rows = []
    spark = session("local[*]")
    for mode in ("none", "cache", "disk_only"):
        files = raw_files(month)
        def fn() -> None:
            df = build_events(read_raw(spark, files), 1000)
            if mode == "cache":
                df = df.cache()
            elif mode == "disk_only":
                df = df.persist(StorageLevel.DISK_ONLY)
            queries(df)
            if mode != "none":
                df.unpersist(blocking=True)
        rows.append({"month": month, "mode": mode, "files": len(files), "queries": 4, **measure(spark, fn), **machine()})
        print(rows[-1], flush=True)
    write("caching", rows)


def cores(month: str) -> None:
    rows = []
    files = raw_files(month)
    for n in (1, 2, 4, 8):
        spark = session(f"local[{n}]")
        fn = lambda: read_raw(spark, files).groupBy("type").count().collect()  # noqa: E731
        # warm-up yok: local[1] süresi uzun; her ayar ilk koşusunda JIT ısınması payı taşır
        m = measure(spark, fn, warm=(n != 1))
        rows.append({"engine": "spark", "month": month, "cores": n, "files": len(files), **m, **machine()})
        print(rows[-1], flush=True)
        spark.stop()
    write("cores", rows)


def pandas_base(month: str) -> None:
    """Tek süreç: satır satır JSON, tip sayımı (cores deneyi ile aynı iş)."""
    files = raw_files(month)
    def fn() -> Counter:
        c: Counter = Counter()
        for f in files:
            with gzip.open(f, "rb") as fh:
                for line in fh:
                    t = json.loads(line)["type"]
                    if t in TYPES:
                        c[t] += 1
        return c
    rows = [{"engine": "python_single", "month": month, "cores": 1, "files": len(files),
             **measure(None, fn, warm=False), **machine()}]
    write("python_baseline", rows)
    print(rows[0])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["partitions", "shuffle", "caching", "cores", "python"])
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--month", default="2024-06")
    a = ap.parse_args()
    {"partitions": lambda: partitions(a.year), "shuffle": lambda: shuffle(a.year), "caching": lambda: caching(a.month),
     "cores": lambda: cores(a.month), "python": lambda: pandas_base(a.month)}[a.exp]()


if __name__ == "__main__":
    main()
