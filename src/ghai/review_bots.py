"""PR inceleme ve yorum olayları: kim inceliyor? AI review botlarının payı.

Örneklem: data/raw (Ocak 2021 – Eylül 2025) ve varsa data/raw_ext (uzatma, Ekim 2025 – Aralık 2026).
Olay tipi ve hesap adı Ekim 2025 payload kırpmasından etkilenmez.

ETL yalnız Push/PR/Create/Issues olaylarını tutuyor; bu modül aynı ham dosyalardan PR inceleme olaylarını ayrı çıkarır.

Olaylar:
- PullRequestReviewEvent         (bir review: approve / comment / request changes)
- PullRequestReviewCommentEvent  (diff satırına yorum)
- IssueCommentEvent              yalnız PR üzerindekiler (payload.issue.pull_request dolu)

"AI review" = ilk iki tipten biri ve hesap configs/review_bots.yaml ai_review listesinde.
IssueCommentEvent ayrı raporlanır: "Copilot" hesabı hem review botu hem coding agent'ın yorumları için kullanılıyor.

Kullanım:
  python -m ghai.review_bots extract [--master local[12]]   # ham json.gz -> data/parquet/reviews (git dışı)
  python -m ghai.review_bots actors                         # bot hesapları listesi (sınıflandırma için)
  python -m ghai.review_bots summarize                      # aylık tablolar
Çıktı: results/tables/review_actors.csv, review_bots_monthly.csv, review_share_monthly.csv, review_tool_share.csv
"""
from __future__ import annotations

import argparse
import glob
import time

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import yaml
from pyspark.sql import functions as F, types as T

from .etl import spark_session, st
from .sampling import ROOT

S, L = T.StringType(), T.LongType()
TYPES = ("PullRequestReviewEvent", "PullRequestReviewCommentEvent", "IssueCommentEvent")
REVIEW_TYPES = ("PullRequestReviewEvent", "PullRequestReviewCommentEvent")
OUT = ROOT / "data" / "parquet" / "reviews"
TAB = ROOT / "results" / "tables"
SCHEMA = st(
    id=S, type=S, created_at=S,
    actor=st(login=S),
    repo=st(id=L),
    payload=st(
        action=S,
        review=st(state=S),
        pull_request=st(number=L, user=st(login=S)),
        issue=st(number=L, pull_request=st(url=S), user=st(login=S)),
    ),
)


def extract(master: str, globs: tuple[str, ...] = ("data/raw/*/*/*.json.gz", "data/raw_ext/*/*/*.json.gz"),
            out=OUT) -> None:
    paths = sorted(p for g in globs for p in glob.glob(str(ROOT / g)))
    spark = spark_session(master, "ghai-reviews")
    t0 = time.time()
    p = F.col("payload")
    df = (spark.read.schema(SCHEMA).json(paths)
          .filter(F.col("type").isin(*TYPES))
          .filter((F.col("type") != "IssueCommentEvent") | p["issue"]["pull_request"]["url"].isNotNull())
          .select(F.to_timestamp("created_at").alias("ts"), "type", F.col("actor.login").alias("actor"),
                  F.col("repo.id").alias("repo_id"),
                  F.coalesce(p["pull_request"]["number"], p["issue"]["number"]).alias("pr_number"),
                  F.coalesce(p["pull_request"]["user"]["login"], p["issue"]["user"]["login"]).alias("pr_author"),
                  p["action"].alias("action"), p["review"]["state"].alias("review_state"))
          .withColumn("month", F.date_format("ts", "yyyy-MM")))
    df.repartition("month").write.mode("overwrite").partitionBy("month").parquet(str(out))
    n = spark.read.parquet(str(out)).count()
    print(f"extract: {len(paths)} files, {n} rows, {time.time() - t0:.0f} s ({master})", flush=True)
    spark.stop()


def load() -> pd.DataFrame:
    return ds.dataset(OUT, format="parquet", partitioning="hive").to_table().to_pandas()


def actors() -> None:
    """Bot gibi görünen hesaplar ([bot] eki veya 'Copilot'), tip başına olay sayısı ve ilk/son ay."""
    d = load()
    d = d[d.actor.str.endswith("[bot]") | (d.actor == "Copilot")]
    g = d.groupby(["actor", "type"]).size().unstack(fill_value=0)
    span = d.groupby("actor").month.agg(["min", "max"])
    g = g.join(span).assign(total=lambda x: x[list(TYPES)].sum(axis=1)).sort_values("total", ascending=False)
    g.to_csv(TAB / "review_actors.csv")
    print(g.head(60).to_string())


def summarize() -> None:
    cfg = yaml.safe_load((ROOT / "configs" / "review_bots.yaml").read_text())
    ai = {n.lower(): tool for tool, ns in cfg["ai_review"].items() for n in ns}
    d = load()
    d["tool"] = d.actor.str.lower().map(ai)
    d["pr"] = d.repo_id.astype("int64").astype(str) + "#" + d.pr_number.astype("Int64").astype(str)
    rev = d[d.type.isin(REVIEW_TYPES)]
    # bot kırılımı: aylık olay ve farklı PR sayısı
    bots = (d[d.tool.notna()].groupby(["month", "tool", "type"])
            .agg(events=("pr", "size"), prs=("pr", "nunique")).reset_index())
    bots.to_csv(TAB / "review_bots_monthly.csv", index=False)
    # pay: review alan PR'lar içinde AI review alanlar; tüm review olayları içinde AI olanlar
    rows = []
    for mon, g in rev.groupby("month"):
        a = g[g.tool.notna()]
        human = g[~g.actor.str.endswith("[bot]", na=True) & (g.actor != "Copilot")]
        rows.append({"month": mon, "review_events": len(g), "ai_review_events": len(a),
                     "ai_event_pct": round(100 * len(a) / len(g), 3),
                     "reviewed_prs": g.pr.nunique(), "ai_reviewed_prs": a.pr.nunique(),
                     "ai_pr_pct": round(100 * a.pr.nunique() / g.pr.nunique(), 3),
                     "human_reviewed_prs": human.pr.nunique(),
                     "pr_comment_events": int(((d.month == mon) & (d.type == "IssueCommentEvent")).sum())})
    pd.DataFrame(rows).to_csv(TAB / "review_share_monthly.csv", index=False)
    # araç başına: review veya review-comment alan farklı PR, review alan tüm PR'lara oranı
    tool = rev[rev.tool.notna()].groupby(["month", "tool"]).pr.nunique().rename("prs").reset_index()
    tool = tool.merge(rev.groupby("month").pr.nunique().rename("reviewed_prs").reset_index(), on="month")
    tool["pr_pct"] = (100 * tool.prs / tool.reviewed_prs).round(3)
    tool.to_csv(TAB / "review_tool_share.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("extract", "actors", "summarize"))
    ap.add_argument("--master", default="local[12]")
    a = ap.parse_args()
    {"extract": lambda: extract(a.master), "actors": actors, "summarize": summarize}[a.cmd]()


if __name__ == "__main__":
    main()
