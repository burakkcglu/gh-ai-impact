"""Yeni katkıcılar: açılan PR'ların ne kadarı ilk katkı? (GH Archive, Ocak 2021 – Eylül 2025)

`pull_request.author_association` (PR olayı anındaki değer):
  FIRST_TIMER             GitHub'da hiç katkısı olmayan hesabın ilk PR'ı
  FIRST_TIME_CONTRIBUTOR  bu repoya ilk katkı (başka yerde katkısı var)
  CONTRIBUTOR, COLLABORATOR, MEMBER, OWNER, NONE, MANNEQUIN
Yalnız action = "opened" olayları kullanılır: kapanış olayındaki değer merge sonrasında değişebilir
(ilk katkısı merge edilen kişi CONTRIBUTOR olur), bu yüzden ilk katkıların merge oranı buradan hesaplanmaz.

PR yazarı sınıfı hesap adına göre (configs/bots.yaml); ajan dal öneki (configs/ai_signatures.yaml pr_branch_prefixes)
olan PR'lar ayrıca "agent_branch" sayılır.

Kullanım:
  python -m ghai.newcomers extract [--master local[12]]   # data/raw -> data/parquet/pr_assoc (git dışı)
  python -m ghai.newcomers summarize                      # results/tables/newcomers_monthly.csv
"""
from __future__ import annotations

import argparse
import glob
import time

import pandas as pd
import pyarrow.dataset as ds
import yaml
from pyspark.sql import functions as F, types as T

from .etl import spark_session, st
from .review_matrix import author_class
from .sampling import ROOT

S, L = T.StringType(), T.LongType()
OUT = ROOT / "data" / "parquet" / "pr_assoc"
TAB = ROOT / "results" / "tables"
SCHEMA = st(
    type=S, created_at=S,
    repo=st(id=L),
    payload=st(action=S, pull_request=st(number=L, author_association=S, user=st(login=S), head=st(ref=S),
                                         merged=T.BooleanType())),
)
FIRST = ("FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR")


def extract(master: str) -> None:
    paths = sorted(glob.glob(str(ROOT / "data/raw/*/*/*.json.gz")))
    spark = spark_session(master, "ghai-newcomers")
    t0 = time.time()
    pr = F.col("payload.pull_request")
    df = (spark.read.schema(SCHEMA).json(paths)
          .filter((F.col("type") == "PullRequestEvent") & F.col("payload.action").isin("opened", "closed"))
          .select(F.date_format(F.to_timestamp("created_at"), "yyyy-MM").alias("month"),
                  F.col("payload.action").alias("action"), F.col("repo.id").alias("repo_id"),
                  pr["number"].alias("pr_number"), pr["user"]["login"].alias("author"),
                  pr["author_association"].alias("assoc"), pr["head"]["ref"].alias("head_ref"),
                  pr["merged"].alias("merged")))
    df.repartition("month").write.mode("overwrite").partitionBy("month").parquet(str(OUT))
    n = spark.read.parquet(str(OUT)).count()
    print(f"extract: {len(paths)} files, {n} rows, {time.time() - t0:.0f} s ({master})", flush=True)
    spark.stop()


def summarize() -> None:
    bots = yaml.safe_load((ROOT / "configs" / "bots.yaml").read_text())
    pre = [p for ps in yaml.safe_load((ROOT / "configs" / "ai_signatures.yaml").read_text())["pr_branch_prefixes"].values()
           for p in ps]
    d = ds.dataset(OUT, format="parquet", partitioning="hive").to_table().to_pandas()
    d["cls"], _ = author_class(d.author, bots)
    d.loc[(d.cls == "human") & d.head_ref.fillna("").str.startswith(tuple(pre)), "cls"] = "agent_branch"
    o = d[d.action == "opened"]
    t = o.groupby(["month", "cls", "assoc"]).size().unstack(fill_value=0)
    t["opened"] = t.sum(axis=1)
    for a in ("FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR", "NONE", "CONTRIBUTOR", "OWNER"):
        t[f"{a.lower()}_pct"] = (100 * t.get(a, 0) / t.opened).round(3)
    t["first_any_pct"] = (100 * t[[c for c in FIRST if c in t]].sum(axis=1) / t.opened).round(3)
    t = t.reset_index()
    t.columns.name = None
    t.to_csv(TAB / "newcomers_monthly.csv", index=False)
    # kapanış olayında değer değişiyor mu? merge edilen PR'larda FIRST_* payı (merge sonrası yeniden hesaplanıyorsa ~0)
    c = d[(d.action == "closed") & (d.cls == "human")]
    chk = c.groupby("merged").assoc.apply(lambda s: round(100 * s.isin(FIRST).mean(), 3))
    print("kapanış olayında FIRST_* payı (merged False/True):", chk.to_dict())
    h = t[t.cls == "human"].set_index("month")
    print(h.loc[h.index.isin(["2021-06", "2022-06", "2023-06", "2024-06", "2025-01", "2025-04", "2025-06", "2025-09"]),
                ["opened", "first_timer_pct", "first_time_contributor_pct", "first_any_pct", "none_pct"]].to_string())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("extract", "summarize"))
    ap.add_argument("--master", default="local[12]")
    a = ap.parse_args()
    extract(a.master) if a.step == "extract" else summarize()


if __name__ == "__main__":
    main()
