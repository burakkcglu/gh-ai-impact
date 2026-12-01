"""Elle kontrol için AI işaretli / işaretsiz örnek çeker (sabit seed).

Çıktı: data/signal_review_<seed>.csv (mesaj metni içerdiği için git'e girmez)
"""
from __future__ import annotations

import csv
import sys

from pyspark.sql import functions as F

from . import signals
from .etl import spark_session
from .sampling import ROOT

SEED, PER_TOOL, N_NEG = 411, 10, 50  # seed komut satırından değişir


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else SEED
    spark = spark_session("local[*]", "signal-sample")
    d1, d2 = str(ROOT / "data/parquet"), str(ROOT / "data/parquet_samples")
    keep = F.col("created_at") < "2025-09-10"
    c = spark.read.parquet(f"{d1}/commits").unionByName(spark.read.parquet(f"{d2}/commits").filter(keep))
    c = c.filter("is_distinct").cache()
    e = spark.read.parquet(f"{d1}/events").unionByName(spark.read.parquet(f"{d2}/events").filter(keep))
    prs = e.filter("type = 'PullRequestEvent' and action = 'opened'").cache()
    out = []
    print("commit işaret sayıları:")
    for tool in signals.load("ai_signatures.yaml")["commit_message"]:
        sub = c.filter(f"ai_{tool}")
        print(f"  {tool}: {sub.count()} commit, {sub.select('repo').distinct().count()} repo")
        # aynı repodan tek örnek: precision'ı tek bir repo belirlemesin
        for r in sub.dropDuplicates(["repo"]).orderBy(F.rand(seed)).limit(PER_TOOL).collect():
            out.append(("commit", tool, r["created_at"], r["repo"], r["author_name"], r["message"]))
    print("PR işaret sayıları:")
    for col, kind in (("pr_branch_tool", "pr_branch"), ("pr_agent_login_tool", "pr_login")):
        for r0 in prs.filter(F.col(col).isNotNull()).groupBy(col).count().collect():
            print(f"  {kind}:{r0[0]}: {r0[1]}")
            for r in (prs.filter(F.col(col) == r0[0]).dropDuplicates(["repo"]).orderBy(F.rand(seed)).limit(8).collect()):
                out.append((kind, r0[0], r["created_at"], r["repo"], r["pr_author"], f"{r['pr_head_ref']} | {r['pr_title']}"))
    for r in c.filter("not ai_any and actor_class = 'human'").orderBy(F.rand(seed)).limit(N_NEG).collect():
        out.append(("commit", "none", r["created_at"], r["repo"], r["author_name"], r["message"]))
    with open(ROOT / "data" / f"signal_review_{seed}.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["idx", "kind", "tool", "created_at", "repo", "author", "text"])
        w.writerows((i, *o) for i, o in enumerate(out))
    print(len(out), "satır")
    spark.stop()


if __name__ == "__main__":
    main()
