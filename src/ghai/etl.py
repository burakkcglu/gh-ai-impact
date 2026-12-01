"""JSON.gz -> Parquet. İki tablo yazar:

events/  : Push, PullRequest, Create, Issues olayları (olay başına bir satır)
commits/ : PushEvent içindeki commit'ler (push başına en fazla 20), AI imza bayraklarıyla

Kullanım: python -m ghai.etl --input 'data/raw/2025/09/*.json.gz' --output data/parquet [--master local[6]]
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import time
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession, functions as F, types as T

from . import signals
from .sampling import ROOT, load_config

LOG = ROOT / "results" / "logs" / "etl_log.csv"
TYPES = ("PushEvent", "PullRequestEvent", "CreateEvent", "IssuesEvent")

S, L, B = T.StringType(), T.LongType(), T.BooleanType()


def st(**fields: T.DataType) -> T.StructType:
    return T.StructType([T.StructField(k, v) for k, v in fields.items()])


SCHEMA = st(
    id=S, type=S, created_at=S,
    actor=st(id=L, login=S),
    repo=st(id=L, name=S),
    payload=st(
        action=S, ref=S, ref_type=S, size=L, distinct_size=L, number=L,
        commits=T.ArrayType(st(sha=S, message=S, distinct=B, author=st(name=S))),
        pull_request=st(
            id=L, merged=B, additions=L, deletions=L, changed_files=L, commits=L,
            created_at=S, closed_at=S, merged_at=S, title=S, draft=B,
            user=st(login=S),
            head=st(ref=S),
            base=st(ref=S, repo=st(language=S)),
        ),
    ),
)


def spark_session(master: str, app: str = "ghai-etl", memory: str = "8g") -> SparkSession:
    return (
        SparkSession.builder.master(master).appName(app)
        .config("spark.driver.memory", memory)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )


def read_raw(spark: SparkSession, paths: list[str]) -> DataFrame:
    """Şema elle verilir: çıkarım ikinci bir okuma gerektirir."""
    df = spark.read.schema(SCHEMA).json(paths)
    ts = F.to_timestamp("created_at")
    return df.filter(F.col("type").isin(*TYPES)).withColumn("ts", ts)


def build_events(raw: DataFrame, cap: int) -> DataFrame:
    p, pr = F.col("payload"), F.col("payload.pull_request")
    return raw.select(
        F.col("id").alias("event_id"), "type", F.col("ts").alias("created_at"),
        F.col("actor.login").alias("actor"), signals.account_class(F.col("actor.login")).alias("actor_class"),
        F.col("repo.id").alias("repo_id"), F.col("repo.name").alias("repo"),
        p["action"].alias("action"), p["ref"].alias("ref"), p["ref_type"].alias("ref_type"),
        p["size"].alias("push_size"), p["distinct_size"].alias("push_distinct_size"),
        # least() null'ı yok sayar; distinct_size null ise (push değil ya da kırpılmış) sonuç da null olmalı
        F.when(p["distinct_size"].isNotNull(), F.least(p["distinct_size"], F.lit(cap))).alias("push_commits_capped"),
        # commits yoksa size() -1 verir; null yap
        F.when(p["commits"].isNotNull(), F.size(p["commits"])).alias("commits_listed"),
        pr["id"].alias("pr_id"), p["number"].alias("pr_number"),
        pr["merged"].alias("pr_merged"), pr["additions"].alias("pr_additions"),
        pr["deletions"].alias("pr_deletions"), pr["changed_files"].alias("pr_changed_files"),
        pr["commits"].alias("pr_commits"),
        F.to_timestamp(pr["created_at"]).alias("pr_created_at"),
        F.to_timestamp(pr["closed_at"]).alias("pr_closed_at"),
        F.to_timestamp(pr["merged_at"]).alias("pr_merged_at"),
        pr["draft"].alias("pr_draft"), pr["title"].alias("pr_title"),
        pr["user"]["login"].alias("pr_author"),
        signals.account_class(pr["user"]["login"]).alias("pr_author_class"),
        signals.agent_tool(pr["user"]["login"]).alias("pr_agent_login_tool"),
        pr["head"]["ref"].alias("pr_head_ref"),
        signals.branch_tool(pr["head"]["ref"]).alias("pr_branch_tool"),
        pr["base"]["repo"]["language"].alias("pr_language"),
        F.year("ts").alias("year"), F.month("ts").alias("month"),
    )


def build_commits(raw: DataFrame) -> DataFrame:
    base = raw.filter(F.col("type") == "PushEvent").select(
        F.col("id").alias("event_id"), F.col("ts").alias("created_at"),
        F.col("actor.login").alias("actor"), signals.account_class(F.col("actor.login")).alias("actor_class"),
        F.col("repo.name").alias("repo"), F.explode("payload.commits").alias("c"),
        F.year("ts").alias("year"), F.month("ts").alias("month"),
    )
    flags = signals.commit_flags(F.col("c.message"))
    return base.select(
        "event_id", "created_at", "actor", "actor_class", "repo",
        F.col("c.sha").alias("sha"), F.col("c.distinct").alias("is_distinct"),
        F.col("c.author.name").alias("author_name"), F.col("c.message").alias("message"),
        *[c.alias(n) for n, c in flags.items()],
        signals.author_tool(F.col("c.author.name")).alias("ai_author_tool"), "year", "month",
    )


def dir_bytes(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*.parquet"))


def run(spark: SparkSession, paths: list[str], out: Path, cap: int) -> dict[str, object]:
    raw = read_raw(spark, paths)
    start = time.time()
    build_events(raw, cap).write.mode("overwrite").partitionBy("year", "month").parquet(str(out / "events"))
    t_events = time.time() - start
    start = time.time()
    build_commits(raw).write.mode("overwrite").partitionBy("year", "month").parquet(str(out / "commits"))
    t_commits = time.time() - start
    return {
        "files": len(paths), "in_gz_mb": round(sum(Path(x).stat().st_size for x in paths) / 1e6, 1),
        "events_s": round(t_events, 1), "commits_s": round(t_commits, 1),
        "total_s": round(t_events + t_commits, 1),
        "events_mb": round(dir_bytes(out / "events") / 1e6, 1),
        "commits_mb": round(dir_bytes(out / "commits") / 1e6, 1),
        "events_rows": spark.read.parquet(str(out / "events")).count(),
        "commits_rows": spark.read.parquet(str(out / "commits")).count(),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", nargs="+", required=True, help="glob veya dosya listesi")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--master", default="local[*]")
    ap.add_argument("--label", default="")
    args = ap.parse_args()
    paths = sorted(p for g in args.input for p in glob.glob(str(g)))
    if not paths:
        raise SystemExit("girdi yok")
    spark = spark_session(args.master)
    row = {"label": args.label, "master": args.master, "spark": spark.version}
    row |= run(spark, paths, args.output, load_config()["push_commit_cap"])
    spark.stop()
    new = not LOG.exists()
    with open(LOG, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(json.dumps(row))


if __name__ == "__main__":
    main()
