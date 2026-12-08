"""Ablation: işaretli (AI trailer) ve işaretsiz commit mesajlarının üslubu, iki AI tanımı altında.

Senaryolar:
  (a) lower_bound : yalnız işaretliler AI (commit trailer'ı; PR'da ajan hesabı veya dal öneki)
  (b) exposed_<T> : eşik tarihten (T) sonraki tüm aktivite "AI-exposed", öncesi değil

Mesaj üslubu trailer satırları ve "Generated with Claude Code" satırı silindikten sonra ölçülür;
yoksa işaretliler yalnız trailer yüzünden çok satırlı görünür. Merge commit'leri çıkarılır.
Kapsam: is_distinct commit'ler, push eden hesap insan (actor_class = 'human'), Oca 2021 – Eyl 2025.

Kullanım: python -m ghai.ablation [--parquet data/parquet] [--out results/tables] [--rebuild]
Çıktı: ablation_style.csv, ablation_style_monthly.csv, ablation_scenarios.csv, ablation_pr_tools.csv,
       ablation_repo_before_after.csv (--only before_after: yalnız bu)
Ara veri: data/parquet/ablation_features (git dışı)
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from pyspark.sql import Column, DataFrame, SparkSession, functions as F

from . import signals
from .aggregate import month_col, rows_of
from .etl import spark_session
from .full_check import write
from .sampling import ROOT, load_config

# Üslup ölçülmeden önce silinen satırlar (tüm gruplara aynı uygulanır).
STRIP = [
    r"(?im)^[ \t]*(co-authored-by|signed-off-by|reviewed-by|change-id)[ \t]*:.*$",
    r"(?im)^.*generated with \[?claude code.*$",
]
MERGE = r"^Merge (pull request|branch|remote-tracking branch|tag|commit) "
CONVENTIONAL = r"(?i)^(feat|fix|chore|docs|refactor|test|tests|style|perf|build|ci|revert)(\([^)]*\))?!?: "
BULLET = r"(?m)^[ \t]*[-*•][ \t]+\S"
TOOL_ORDER = ("claude", "copilot", "cursor", "codex", "gemini", "devin", "jules", "aider")
METRICS = ("median_chars", "mean_chars", "median_subject_chars", "multiline_pct", "conventional_pct", "bullet_pct")


def thresholds() -> dict[str, str]:
    """Senaryo (b) eşikleri: milestones.yaml'dan, etiket -> tarih."""
    want = {"ChatGPT": "chatgpt", "Claude Code GA": "claude_code_ga"}
    return {want[m["label"]]: m["date"] for m in signals.load("milestones.yaml")["milestones"] if m["label"] in want}


def clean(message: Column) -> Column:
    out = message
    for p in STRIP:
        out = F.regexp_replace(out, p, "")
    out = F.regexp_replace(out, r"(?i)^aider:[ \t]*", "")
    return F.regexp_replace(out, r"^\s+|\s+$", "")  # trim() satır sonlarını silmez


def features(co: DataFrame) -> DataFrame:
    """Commit başına küçük bir satır: grup, araç ve üslup ölçüleri."""
    flags = signals.commit_flags(F.col("message"))
    for name, c in flags.items():
        co = co.withColumn(name, c)
    tool: Column | None = None
    for t in TOOL_ORDER:
        tool = F.when(F.col(f"ai_{t}"), t) if tool is None else tool.when(F.col(f"ai_{t}"), t)
    cm = F.col("cm")
    return (
        co.filter("is_distinct and actor_class = 'human' and message is not null")
        .filter(~F.col("message").rlike(MERGE))
        .withColumn("cm", clean(F.col("message")))
        .filter(F.length(cm) > 0)
        .select(
            "year", "month", F.to_date("created_at").alias("day"), "repo", "actor", "sha",
            F.when(F.col("ai_any"), "marked").when(F.col("ai_author_tool").isNotNull(), "author_only")
            .otherwise("unmarked").alias("grp"),
            tool.alias("tool"),
            F.length(cm).alias("chars"),
            F.length(F.substring_index(cm, "\n", 1)).alias("subject_chars"),
            cm.rlike(r"\n\s*\S").alias("multiline"),
            cm.rlike(CONVENTIONAL).alias("conventional"),
            cm.rlike(BULLET).alias("bullet"),
        )
    )


def style_aggs() -> list[Column]:
    return [
        F.count("*").alias("n_commits"),
        F.countDistinct("repo").alias("n_repos"),
        F.countDistinct("actor").alias("n_actors"),
        F.percentile_approx("chars", 0.5).alias("median_chars"),
        F.round(F.avg("chars"), 1).alias("mean_chars"),
        F.percentile_approx("subject_chars", 0.5).alias("median_subject_chars"),
        F.round(100 * F.avg(F.col("multiline").cast("int")), 2).alias("multiline_pct"),
        F.round(100 * F.avg(F.col("conventional").cast("int")), 2).alias("conventional_pct"),
        F.round(100 * F.avg(F.col("bullet").cast("int")), 2).alias("bullet_pct"),
    ]


def repo_avg(df: DataFrame) -> dict[str, Any]:
    """Her repo eşit ağırlıkta: repo içi oranların ortalaması (birkaç büyük repo baskın olmasın diye)."""
    per = df.groupBy("repo").agg(*[F.avg(F.col(c).cast("int")).alias(c) for c in ("multiline", "conventional", "bullet")])
    r = per.agg(*[F.round(100 * F.avg(c), 2).alias(f"{c}_pct_repo_avg") for c in ("multiline", "conventional", "bullet")]).collect()[0]
    return r.asDict()


def top10_share(df: DataFrame, n: int) -> float:
    top = df.groupBy("repo").count().orderBy(F.desc("count")).limit(10).agg(F.sum("count")).collect()[0][0] or 0
    return round(100 * top / n, 1) if n else 0.0


def style_table(ft: DataFrame, cc_ga: str, chatgpt: str) -> list[dict[str, Any]]:
    post = ft.filter(F.col("day") >= cc_ga)
    marked_repos = post.filter("grp = 'marked'").select("repo").distinct()
    parts: list[tuple[str, str, DataFrame]] = [
        ("before_chatgpt", "unmarked", ft.filter((F.col("day") < chatgpt) & (F.col("grp") == "unmarked"))),
        ("after_claude_code_ga", "unmarked", post.filter("grp = 'unmarked'")),
        ("after_claude_code_ga", "unmarked_same_repos", post.filter("grp = 'unmarked'").join(marked_repos, "repo")),
        ("after_claude_code_ga", "author_only", post.filter("grp = 'author_only'")),
        ("after_claude_code_ga", "marked", post.filter("grp = 'marked'")),
    ]
    parts += [("after_claude_code_ga", f"marked_{t}", post.filter((F.col("grp") == "marked") & (F.col("tool") == t)))
              for t in TOOL_ORDER]
    out = []
    for period, grp, df in parts:
        r = df.agg(*style_aggs()).collect()[0].asDict()
        if not r["n_commits"]:
            continue
        out.append({"period": period, "group": grp, **r, **repo_avg(df), "top10_repo_share_pct": top10_share(df, r["n_commits"])})
    return out


def monthly_style(ft: DataFrame) -> list[dict[str, Any]]:
    g = ft.filter("grp in ('marked','unmarked')").withColumn("m", month_col()).groupBy("m", "grp").agg(*style_aggs())
    return sorted(({"month": r.pop("m"), "group": r.pop("grp"), **r} for r in rows_of(g)), key=lambda r: (r["group"], r["month"]))


def pr_aggs() -> list[Column]:
    return [
        F.count("*").alias("prs_closed"),
        F.round(100 * F.avg(F.col("pr_merged").cast("int")), 2).alias("merge_rate_pct"),
        F.percentile_approx(F.expr("pr_additions + pr_deletions"), 0.5).alias("median_pr_lines"),
        F.round(F.percentile_approx("open_h", 0.5), 3).alias("median_open_hours"),
    ]


def closed_prs(ev: DataFrame, last: str) -> DataFrame:
    """Kapanan PR'lar; otomasyon botları hariç (insan ve AI ajanı hesapları)."""
    return (ev.withColumn("m", month_col()).filter(F.col("m") <= last)
            .filter("type = 'PullRequestEvent' and action = 'closed' and pr_author_class in ('human','ai_agent')")
            .withColumn("open_h", (F.col("pr_closed_at").cast("long") - F.col("pr_created_at").cast("long")) / 3600)
            .withColumn("pr_ai", (F.col("pr_author_class") == "ai_agent") | F.col("pr_branch_tool").isNotNull())
            .withColumn("day", F.to_date("created_at")))


def pr_tools(pr: DataFrame) -> list[dict[str, Any]]:
    """Senaryo (a)'daki AI PR'larının araç kırılımı. self_closed: PR'ı açan hesap kapatmış."""
    tool = F.coalesce("pr_agent_login_tool", "pr_branch_tool")
    g = pr.withColumn("tool", F.when(F.col("pr_ai"), tool).otherwise("non_ai")).groupBy("tool").agg(
        *pr_aggs(), F.countDistinct("repo").alias("n_repos"),
        F.round(100 * F.avg((F.col("open_h") < 0.05).cast("int")), 1).alias("closed_under_3min_pct"),
        F.round(100 * F.avg((F.col("actor") == F.col("pr_author")).cast("int")), 1).alias("self_closed_pct"))
    return sorted(rows_of(g), key=lambda r: -r["prs_closed"])


def scenarios(ft: DataFrame, pr: DataFrame, ths: dict[str, str]) -> list[dict[str, Any]]:
    """Her senaryoda AI ve AI-olmayan grubun commit üslubu ve PR ölçüleri."""
    co = ft.filter("grp in ('marked','unmarked')")
    defs: list[tuple[str, str, Column, Column]] = [("lower_bound", "", F.col("grp") == "marked", F.col("pr_ai"))]
    defs += [(f"exposed_{k}", v, F.col("day") >= v, F.col("day") >= v) for k, v in ths.items()]
    n_all = co.count()
    out = []
    for name, th, c_ai, p_ai in defs:
        cs = {r["ai"]: r.asDict() for r in co.withColumn("ai", c_ai).groupBy("ai").agg(*style_aggs()).collect()}
        ps = {r["ai"]: r.asDict() for r in pr.withColumn("ai", p_ai).groupBy("ai").agg(*pr_aggs()).collect()}
        for ai in (True, False):
            c, p = cs.get(ai, {}), ps.get(ai, {})
            out.append({"scenario": name, "threshold": th, "group": "ai" if ai else "non_ai",
                        "commit_share_pct": round(100 * (c.get("n_commits") or 0) / n_all, 3),
                        **{k: c.get(k) for k in ("n_commits", *METRICS)},
                        **{k: p.get(k) for k in ("prs_closed", "merge_rate_pct", "median_pr_lines", "median_open_hours")}})
    return out


def before_after_first_mark(ft: DataFrame) -> list[dict[str, Any]]:
    """İşaretli commit'i olan repo (veya repo+hesap) içinde, ilk işaretli commit'ten önceki ve sonraki
    işaretsiz commit'ler. subset=both: hem önce hem sonra işaretsiz commit'i olan birimler.
    *_unit_avg: her birim eşit ağırlıkta."""
    flags = ("multiline", "conventional", "bullet")
    out = []
    for level, keys in (("repo", ["repo"]), ("repo_actor", ["repo", "actor"])):
        first = ft.filter("grp = 'marked'").groupBy(*keys).agg(F.min("day").alias("first_day"))
        un = ft.filter("grp = 'unmarked'").join(first, keys).withColumn(
            "phase", F.when(F.col("day") < F.col("first_day"), "before")
            .when(F.col("day") == F.col("first_day"), "same_day").otherwise("after")).cache()
        both = un.groupBy(*keys).agg(F.countDistinct(F.when(F.col("phase") != "same_day", F.col("phase"))).alias("k")) \
            .filter("k = 2").select(*keys)
        for subset, df in (("all", un), ("both", un.join(both, keys))):
            per = df.groupBy(*keys, "phase").agg(*[F.avg(F.col(c).cast("int")).alias(c) for c in flags])
            unit = {r["phase"]: r.asDict() for r in per.groupBy("phase").agg(
                F.count("*").alias("n_units"), *[F.round(100 * F.avg(c), 2).alias(f"{c}_pct_unit_avg") for c in flags]).collect()}
            for r in df.groupBy("phase").agg(*style_aggs()).collect():
                d = r.asDict()
                u = unit[d["phase"]]
                out.append({"level": level, "subset": subset, "phase": d.pop("phase"), **d,
                            "n_units": u["n_units"], **{f"{c}_pct_unit_avg": u[f"{c}_pct_unit_avg"] for c in flags}})
        un.unpersist()
    order = {"before": 0, "same_day": 1, "after": 2}
    return sorted(out, key=lambda r: (r["level"], r["subset"], order[r["phase"]]))


def build(spark: SparkSession, parquet: Path, rebuild: bool) -> DataFrame:
    path = parquet / "ablation_features"
    if rebuild or not path.exists():
        co = spark.read.parquet(str(parquet / "commits"))
        features(co).write.mode("overwrite").partitionBy("year", "month").parquet(str(path))
    return spark.read.parquet(str(path))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, default=ROOT / "data" / "parquet")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "tables")
    ap.add_argument("--rebuild", action="store_true", help="ara özellik tablosunu yeniden üret")
    ap.add_argument("--only", choices=("all", "before_after"), default="all")
    args = ap.parse_args()
    last = load_config()["report_windows"]["ratio_end"]
    ths = thresholds()
    spark = spark_session("local[*]", "ghai-ablation")
    ft = build(spark, args.parquet, args.rebuild)
    ft = ft.withColumn("m", month_col()).filter(F.col("m") <= last).drop("m").cache()
    write(args.out, "ablation_repo_before_after.csv", before_after_first_mark(ft))
    if args.only == "before_after":
        spark.stop()
        return
    pr = closed_prs(spark.read.parquet(str(args.parquet / "events")), last).cache()
    write(args.out, "ablation_style.csv", style_table(ft, ths["claude_code_ga"], ths["chatgpt"]))
    write(args.out, "ablation_style_monthly.csv", monthly_style(ft))
    write(args.out, "ablation_scenarios.csv", scenarios(ft, pr, ths))
    write(args.out, "ablation_pr_tools.csv", pr_tools(pr))
    spark.stop()


if __name__ == "__main__":
    main()
