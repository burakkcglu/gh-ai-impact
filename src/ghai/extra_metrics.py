"""Proposal'da olup ana tablolarda olmayan aylık ölçüler: revert payı, issue sayıları, script'siz merge oranı.

Revert: commit mesajı 'Revert "' ile başlıyor ya da "This reverts commit <sha>" içeriyor. Kapsam: insan hesabının push'ladığı
distinct commit'ler; yüksek hacimli hesaplar (ghai.script_accounts, main eşiği) ayrıca çıkarılır.
Issue olaylarında açılış zamanı yok (yalnız action); bu yüzden kapanma süresi hesaplanamaz, yalnız sayı verilir.

Kullanım: python -m ghai.extra_metrics
Çıktı (results/tables/): monthly_reverts.csv, monthly_issues.csv, monthly_merge_filtered.csv
"""
from __future__ import annotations

import pandas as pd
from pyspark.sql import functions as F

from .aggregate import EXCL, b, month_col
from .etl import spark_session
from .sampling import ROOT, load_config
from .script_accounts import LEVELS

P, T = ROOT / "data" / "parquet", ROOT / "results" / "tables"
REVERT = r'(?s)^Revert "|This reverts commit [0-9a-f]{7,40}'


def main() -> None:
    win = load_config()["report_windows"]
    spark = spark_session("local[*]", "ghai-extra")
    ev = spark.read.parquet(str(P / "events")).withColumn("m", month_col())
    co = spark.read.parquet(str(P / "commits")).withColumn("m", month_col())
    lv = LEVELS["main"]
    bad = F.broadcast(ev.filter("actor_class = 'human'").groupBy("m", "actor").agg(
        b("type = 'PushEvent'").alias("p"), b("type = 'CreateEvent' and ref_type = 'repository'").alias("r"),
        b("type = 'PullRequestEvent' and action = 'opened'").alias("o"))
        .filter(f"p >= {lv[0]} or r >= {lv[1]} or o >= {lv[2]}").select("m", "actor", F.lit(True).alias("hv"))).cache()
    print("yüksek hacimli hesap-ay:", bad.count())

    c = (co.filter("is_distinct and actor_class = 'human'").join(bad, ["m", "actor"], "left")
         .withColumn("rev", F.coalesce(F.col("message").rlike(REVERT), F.lit(False)))
         .groupBy("m").agg(F.count("*").alias("commits"), b("rev").alias("reverts"),
                           b("hv is null").alias("commits_filtered"), b("rev and hv is null").alias("reverts_filtered"),
                           b("ai_any and hv is null").alias("ai_commits"), b("rev and ai_any and hv is null").alias("ai_reverts"))
         .toPandas().sort_values("m"))
    c = c[c.m <= win["ratio_end"]].fillna(0)
    c["revert_pct"] = (100 * c.reverts / c.commits).round(4)
    c["revert_filtered_pct"] = (100 * c.reverts_filtered / c.commits_filtered).round(4)
    c.rename(columns={"m": "month"}).to_csv(T / "monthly_reverts.csv", index=False)

    i = (ev.filter("type = 'IssuesEvent' and actor_class = 'human'").join(bad, ["m", "actor"], "left").groupBy("m")
         .agg(b("action = 'opened'").alias("opened"), b("action = 'closed'").alias("closed"),
              b("action = 'opened' and hv is null").alias("opened_filtered")).toPandas().sort_values("m"))
    i = i[(i.m <= win["absolute_end"]) & ~i.m.isin(EXCL)]
    i.rename(columns={"m": "month"}).to_csv(T / "monthly_issues.csv", index=False)

    q = (ev.filter("type = 'PullRequestEvent' and action = 'closed' and pr_author_class = 'human'")
         .join(bad.withColumnRenamed("actor", "pr_author"), ["m", "pr_author"], "left").groupBy("m")
         .agg(F.count("*").alias("closed"), b("pr_merged").alias("merged"), b("hv is null").alias("closed_filtered"),
              b("pr_merged and hv is null").alias("merged_filtered"),
              F.expr("percentile_approx(case when hv is null then pr_additions + pr_deletions end, 0.5)").alias("median_pr_lines_filtered"))
         .toPandas().sort_values("m"))
    q = q[q.m <= win["ratio_end"]]
    q["merge_rate_pct"] = (100 * q.merged / q.closed).round(2)
    q["merge_rate_filtered_pct"] = (100 * q.merged_filtered / q.closed_filtered).round(2)
    q.rename(columns={"m": "month"}).to_csv(T / "monthly_merge_filtered.csv", index=False)
    spark.stop()
    pd.set_option("display.width", 220, "display.max_columns", 20)
    for d in (c, i, q):
        d["y"] = d.m.str[:4]
        print(d.groupby("y").mean(numeric_only=True).round(3).to_string(), "\n", d.tail(5).to_string(index=False))


if __name__ == "__main__":
    main()
