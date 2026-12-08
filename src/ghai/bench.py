"""Local Spark deneyleri: partitions, shuffle, caching, cores, scale. Her ayar 3 kez koşulur, medyan raporlanır.

Kullanım: python -m ghai.bench partitions|shuffle|caching|cores|python|scale [--year 2024] [--month 2024-06]
  shuffle_heavy: commit tablosunda countDistinct (büyük shuffle), AQE x shuffle partitions.
  scale: aynı iş (ham json.gz -> 4 olay tipi -> tip/PR/commit özeti + en aktif 100 repo) 1/6/12 ayda;
         Spark local[12], Spark local[1] ve Pandas (dosya dosya). Süre, olay/sn, tepe bellek (süreç ağacı RSS).
Çıktı: results/bench/<deney>.csv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import platform
import statistics
import threading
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


class PeakRSS:
    """Bu sürecin ve alt süreçlerinin (Spark JVM) toplam RSS'ini örnekler; en yüksek değer GB."""

    def __init__(self, every: float = 0.2) -> None:
        self.every, self.peak, self._stop = every, 0, threading.Event()

    def _total(self) -> int:
        p = psutil.Process(os.getpid())
        tot = p.memory_info().rss
        for c in p.children(recursive=True):
            try:
                tot += c.memory_info().rss
            except psutil.Error:
                pass
        return tot

    def __enter__(self) -> "PeakRSS":
        self.peak = self._total()
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        return self

    def _run(self) -> None:
        while not self._stop.wait(self.every):
            self.peak = max(self.peak, self._total())

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        self._t.join()
        self.peak = max(self.peak, self._total())


def months_of(year: int, n: int) -> list[str]:
    """1 ay: Haziran; 6 ay: Ocak-Haziran; 12 ay: tüm yıl."""
    ms = {1: [6], 6: list(range(1, 7)), 12: list(range(1, 13))}[n]
    return [f"{year}-{m:02d}" for m in ms]


def spark_pipeline(spark: SparkSession, files: list[str]) -> dict[str, object]:
    df = read_raw(spark, files).select(
        "type", F.col("repo.name").alias("repo"), F.col("payload.action").alias("action"),
        F.col("payload.distinct_size").alias("ds"), F.col("payload.pull_request.merged").alias("merged"),
    ).persist(StorageLevel.MEMORY_AND_DISK)
    s = df.agg(F.count("*").alias("events"),
               F.sum(F.when((F.col("type") == "PullRequestEvent") & (F.col("action") == "closed"), 1)).alias("pr_closed"),
               F.sum(F.when((F.col("type") == "PullRequestEvent") & (F.col("action") == "closed") & F.col("merged"), 1)).alias("pr_merged"),
               F.sum(F.when(F.col("type") == "PushEvent", F.least(F.col("ds"), F.lit(1000)))).alias("commits")).collect()[0]
    top = df.groupBy("repo").count().orderBy(F.desc("count"), "repo").limit(100).collect()
    df.unpersist(blocking=True)
    return {"events": s["events"], "pr_closed": s["pr_closed"], "pr_merged": s["pr_merged"], "commits": s["commits"],
            "top_repo": top[0]["repo"], "top100_sum": sum(r["count"] for r in top)}


def pandas_pipeline(files: list[str]) -> dict[str, object]:
    """Dosya dosya: satırları json.loads ile okur, DataFrame kurar, kısmi özetleri birleştirir."""
    import pandas as pd
    parts, repo_parts = [], []
    for f in files:
        recs = []
        with gzip.open(f, "rb") as fh:
            for line in fh:
                o = json.loads(line)
                if o["type"] in TYPES:
                    p = o.get("payload") or {}
                    pr = p.get("pull_request") or {}
                    recs.append((o["type"], o["repo"]["name"], p.get("action"), p.get("distinct_size"), pr.get("merged")))
        df = pd.DataFrame.from_records(recs, columns=["type", "repo", "action", "ds", "merged"])
        closed = (df["type"] == "PullRequestEvent") & (df["action"] == "closed")
        parts.append({"events": len(df), "pr_closed": int(closed.sum()),
                      "pr_merged": int((closed & (df["merged"] == True)).sum()),  # noqa: E712
                      "commits": int(df.loc[df["type"] == "PushEvent", "ds"].clip(upper=1000).sum())})
        repo_parts.append(df["repo"].value_counts())
    rc = pd.concat(repo_parts).groupby(level=0).sum()
    top = rc.reset_index().set_axis(["repo", "count"], axis=1).sort_values(["count", "repo"], ascending=[False, True]).head(100)
    return {k: sum(p[k] for p in parts) for k in ("events", "pr_closed", "pr_merged", "commits")} | \
        {"top_repo": top.iloc[0]["repo"], "top100_sum": int(top["count"].sum())}


def scale(year: int, sizes: tuple[int, ...] = (1, 6, 12), engines: tuple[str, ...] = ("spark12", "spark1", "pandas")) -> None:
    rows = []
    out = BENCH / "scale.csv"
    for n in sizes:
        files = [f for m in months_of(year, n) for f in raw_files(m)]
        gz = sum(Path(f).stat().st_size for f in files) / 1e9
        for eng in engines:
            spark = session("local[12]" if eng == "spark12" else "local[1]") if eng.startswith("spark") else None
            fn = (lambda: spark_pipeline(spark, files)) if spark else (lambda: pandas_pipeline(files))
            if eng == "spark12":
                fn()  # ısınma; tek çekirdekli uzun koşularda JIT payı önemsiz, atlanır
            times, peaks, res = [], [], {}
            for _ in range(REPS):
                with PeakRSS() as pk:
                    t = time.time()
                    res = fn()
                    times.append(time.time() - t)
                peaks.append(pk.peak)
            if spark:
                spark.stop()
            med = statistics.median(times)
            rows.append({"engine": eng, "months": n, "files": len(files), "input_gz_gb": round(gz, 2),
                         "median_s": round(med, 1), "min_s": round(min(times), 1), "max_s": round(max(times), 1),
                         "events_per_s": round(res["events"] / med), "peak_rss_gb": round(statistics.median(peaks) / 1e9, 2),
                         **res, **machine()})
            print(rows[-1], flush=True)
            write("scale", rows)  # her satırdan sonra: uzun koşu yarıda kalırsa kayıp olmasın
    print(f"yazıldı: {out}")


def shuffle_heavy(year: int) -> None:
    """Ağır shuffle: commit tablosunda repo x hesap başına benzersiz commit (countDistinct map tarafında birleşmez).
    AQE açık/kapalı x spark.sql.shuffle.partitions."""
    rows = []
    for aqe in ("true", "false"):
        for sp in (12, 50, 200, 800, 2000):
            spark = session("local[12]", spark__sql__adaptive__enabled=aqe, spark__sql__shuffle__partitions=str(sp))
            co = spark.read.parquet(str(ROOT / "data/parquet/commits")).filter(F.col("year") == year)
            fn = lambda: (co.groupBy("repo", "actor").agg(F.countDistinct("sha").alias("n"))  # noqa: E731
                          .orderBy(F.desc("n")).limit(100).collect())
            with PeakRSS() as pk:
                m = measure(spark, fn)
            rows.append({"year": year, "aqe": aqe, "shuffle_partitions": sp, **m,
                         "peak_rss_gb": round(pk.peak / 1e9, 2), **machine()})
            print(rows[-1], flush=True)
            spark.stop()
            write("shuffle_heavy", rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["partitions", "shuffle", "shuffle_heavy", "caching", "cores", "python", "scale"])
    ap.add_argument("--sizes", default="1,6,12")
    ap.add_argument("--engines", default="spark12,spark1,pandas")
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--month", default="2024-06")
    a = ap.parse_args()
    {"partitions": lambda: partitions(a.year), "shuffle": lambda: shuffle(a.year), "shuffle_heavy": lambda: shuffle_heavy(a.year), "caching": lambda: caching(a.month),
     "cores": lambda: cores(a.month), "python": lambda: pandas_base(a.month),
     "scale": lambda: scale(a.year, tuple(map(int, a.sizes.split(","))), tuple(a.engines.split(",")))}[a.exp]()


if __name__ == "__main__":
    main()
