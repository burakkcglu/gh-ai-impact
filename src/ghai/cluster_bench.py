"""Spark standalone cluster deneyleri. Master VM üzerinde koşar (driver client mode).

Local deneylerle aynı işler:
  scale        : ham json.gz -> özet + en aktif 100 repo (bench.spark_pipeline), 2024'ün 1/6/12 ayı.
  shuffle_heavy: commit tablosunda repo x hesap countDistinct, AQE açık/kapalı, 200 shuffle partition.
Her ayar: 1 ısınma + 3 koşu, medyan. Executor tepe belleği Spark REST API'den (process tree RSS).

Kullanım: python -m ghai.cluster_bench --master spark://10.10.1.4:7077 --config d2as_x2 \
          --vm Standard_D2as_v4 --workers 2 --cores 2 --exec-mem 5g [--exp scale,shuffle_heavy]
Çıktı (satır ekler): results/bench/cluster_scale.csv, results/bench/cluster_shuffle.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import time
import urllib.request
from pathlib import Path
from typing import Callable

from pyspark.sql import SparkSession, functions as F

from .bench import BENCH, REPS, months_of, raw_files, shuffle_bytes, spark_pipeline
from .sampling import ROOT


def session(master: str, cores: int, exec_mem: str) -> SparkSession:
    return (SparkSession.builder.master(master).appName("ghai-cluster-bench")
            .config("spark.driver.host", master.split("//")[1].split(":")[0])
            .config("spark.driver.memory", "4g").config("spark.executor.memory", exec_mem)
            .config("spark.executor.cores", str(cores)).config("spark.sql.session.timeZone", "UTC")
            .config("spark.ui.showConsoleProgress", "false")
            .config("spark.executor.processTreeMetrics.enabled", "true")
            .config("spark.executor.metrics.pollingInterval", "1s")
            .getOrCreate())


def executor_peak_gb(spark: SparkSession) -> tuple[float, int]:
    """En büyük executor tepe RSS'i (GB) ve executor sayısı (driver hariç)."""
    sc = spark.sparkContext
    url = f"{sc.uiWebUrl}/api/v1/applications/{sc.applicationId}/allexecutors"
    ex = [e for e in json.load(urllib.request.urlopen(url, timeout=10)) if e["id"] != "driver"]
    peaks = [(e.get("peakMemoryMetrics") or {}).get("ProcessTreeJVMRSSMemory", 0) for e in ex]
    return round(max(peaks, default=0) / 1e9, 2), len({e["hostPort"].split(":")[0] for e in ex if e["isActive"]})


def timed(spark: SparkSession, fn: Callable[[], object]) -> tuple[dict[str, object], object]:
    fn()  # ısınma
    times, reads, writes, res = [], [], [], None
    for _ in range(REPS):
        r0 = shuffle_bytes(spark)
        t = time.time()
        res = fn()
        times.append(time.time() - t)
        r1 = shuffle_bytes(spark)
        reads.append(r1[0] - r0[0])
        writes.append(r1[1] - r0[1])
    med = statistics.median(times)
    return {"median_s": round(med, 1), "min_s": round(min(times), 1), "max_s": round(max(times), 1),
            "shuffle_read_mb": round(statistics.median(reads) / 1e6, 1),
            "shuffle_write_mb": round(statistics.median(writes) / 1e6, 1)}, res


def append(name: str, row: dict[str, object]) -> None:
    BENCH.mkdir(parents=True, exist_ok=True)
    out = BENCH / f"{name}.csv"
    new = not out.exists()
    with open(out, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(json.dumps(row), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--vm", required=True)
    ap.add_argument("--workers", type=int, required=True)
    ap.add_argument("--cores", type=int, required=True, help="worker başına vCPU")
    ap.add_argument("--exec-mem", required=True)
    ap.add_argument("--exp", default="scale,shuffle_heavy")
    ap.add_argument("--sizes", default="1,6,12")
    ap.add_argument("--year", type=int, default=2024)
    a = ap.parse_args()
    spark = session(a.master, a.cores, a.exec_mem)
    # tüm executor'lar bağlanana kadar bekle (en fazla 120 s)
    for _ in range(120):
        if executor_peak_gb(spark)[1] >= a.workers:
            break
        time.sleep(1)
    meta = {"config": a.config, "vm": a.vm, "workers": a.workers, "cores_total": a.workers * a.cores,
            "exec_mem": a.exec_mem, "spark": spark.version}
    exps = a.exp.split(",")
    if "scale" in exps:
        for n in map(int, a.sizes.split(",")):
            files = [f for m in months_of(a.year, n) for f in raw_files(m)]
            gz = sum(Path(f).stat().st_size for f in files) / 1e9
            m, res = timed(spark, lambda: spark_pipeline(spark, files))
            peak, nex = executor_peak_gb(spark)
            append("cluster_scale", {**meta, "months": n, "files": len(files), "input_gz_gb": round(gz, 2), **m,
                                     "events_per_s": round(res["events"] / m["median_s"]),
                                     "exec_peak_rss_gb": peak, "executors": nex, **res})
    if "shuffle_heavy" in exps:
        co = spark.read.parquet(str(ROOT / "data/parquet/commits")).filter(F.col("year") == a.year)
        fn = lambda: (co.groupBy("repo", "actor").agg(F.countDistinct("sha").alias("n"))  # noqa: E731
                      .orderBy(F.desc("n")).limit(100).collect())
        for aqe in ("true", "false"):
            spark.conf.set("spark.sql.adaptive.enabled", aqe)
            spark.conf.set("spark.sql.shuffle.partitions", "200")
            m, _ = timed(spark, fn)
            peak, nex = executor_peak_gb(spark)
            append("cluster_shuffle", {**meta, "year": a.year, "aqe": aqe, "shuffle_partitions": 200, **m,
                                       "exec_peak_rss_gb": peak, "executors": nex})
    spark.stop()


if __name__ == "__main__":
    main()
