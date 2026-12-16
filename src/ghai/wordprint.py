"""Sözcük parmak izi: AI izli commit mesajlarına özgü kelimeler, izsiz commit'lerde zamanla artıyor mu?

lexicon  Kelime listesini seçer. AI izli commit'ler (Haziran–Eylül 2025, insan aktör, ai_any) ile ChatGPT öncesi
         izsiz commit'ler (2022) karşılaştırılır; iki grupta da yalnız temizlenmiş uzunluğu LO–HI karakter olan
         mesajlar (uzunluk etkisini azaltmak için). Repo başına en fazla 20 commit. Belge frekansı log-odds'u
         >= MIN_LOGODDS ve AI izli mesajlarda payı >= MIN_AI_PCT olan kelimeler; araç adları, trailer kalıntıları
         ve DOMAIN listesi (ürün adları, arayüz terimleri) hariç.
         -> results/tables/wordprint_lexicon.csv
series   İzsiz insan commit'lerinde (distinct) listedeki kelimelerden en az birini içeren mesajların aylık payı,
         uzunluk grubuna göre (kısa < 80, orta 80–299, uzun >= 300 karakter). Ocak 2021 – Eylül 2025. Spark.
         -> results/tables/wordprint_monthly.csv
2022 seçimde kullanıldığı için seride 2022 "eğitim" yılıdır; karşılaştırma 2021 ve 2023 sonrasına bakar.
Bu bir tespit yöntemi değildir: beyansız AI kullanımının alt/üst sınırı olarak yorumlanmaz, yalnız üslup kayması.
panel    Aynı repolarda 2023 ve Haziran–Eylül 2025 karşılaştırması. -> results/tables/wordprint_panel.csv
Kullanım: python -m ghai.wordprint {lexicon,series,panel}
"""
from __future__ import annotations

import argparse
import collections
import math
import re

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from .sampling import ROOT

TAB = ROOT / "results" / "tables"
COMMITS = ROOT / "data" / "parquet" / "commits"
STRIP = re.compile(r"(?im)^\s*(co-authored-by|signed-off-by|reviewed-by|change-id|generated with).*$|🤖.*$")
TOK = re.compile(r"[a-z]{4,}")
LO, HI = 150, 1500
MIN_LOGODDS, MIN_AI_PCT, TOP_N = 2.5, 1.0, 25
EXCLUDE = {"claude", "anthropic", "copilot", "cursor", "codex", "gemini", "noreply", "generated", "devin", "jules",
           "aider", "emoji", "https", "github", "http", "openai"}
# Üslup değil, işin türü: ürün/servis adları ve arayüz/alan terimleri (2026-12-16'da ilk listeden elle ayrıldı).
# Bunlar AI ile yapılan projelerin türünü (ör. web arayüzü) ölçer, mesajın üslubunu değil.
DOMAIN = {"railway", "supabase", "vercel", "firebase", "tailwind", "nextjs", "react", "hero", "gradient", "responsive",
          "visual", "positioning", "indicators", "smooth", "dashboard", "animations", "animation", "layout", "mobile",
          "styling", "navigation", "typography", "shadows", "borders", "modal", "button", "buttons", "dark", "theme"}


def clean(m: str) -> str:
    return STRIP.sub("", m or "").strip()


def docfreq(msgs) -> collections.Counter:
    c: collections.Counter = collections.Counter()
    for m in msgs:
        c.update(set(TOK.findall(m.lower())))
    return c


def load(flt, cols=("message", "repo", "ai_any")) -> pd.DataFrame:
    t = ds.dataset(COMMITS, format="parquet", partitioning="hive").to_table(columns=list(cols), filter=flt).to_pandas()
    t["clean"] = t.message.map(clean)
    t["len"] = t.clean.str.len()
    return t[t.len.between(LO, HI)]


def lexicon() -> None:
    base = (pc.field("actor_class") == "human") & (pc.field("is_distinct") == True)  # noqa: E712
    ai = load(base & (pc.field("year") == 2025) & (pc.field("month") >= 6) & (pc.field("ai_any") == True))  # noqa: E712
    old = load(base & (pc.field("year") == 2022) & (pc.field("ai_any") == False))  # noqa: E712
    ai = ai.groupby("repo").head(20)
    old = old.sample(frac=1, random_state=411).groupby("repo").head(20)
    ca, co = docfreq(ai.clean), docfreq(old.clean)
    na, no = len(ai), len(old)
    rows = []
    for w, a in ca.items():
        b = co[w]
        lo = math.log((a + 1) / (na - a + 1)) - math.log((b + 1) / (no - b + 1))
        rows.append({"word": w, "ai_docs": a, "old_docs": b, "ai_pct": round(100 * a / na, 3),
                     "old_pct": round(100 * b / no, 3), "log_odds": round(lo, 3)})
    r = pd.DataFrame(rows)
    r = r[(r.ai_pct >= MIN_AI_PCT) & (r.log_odds >= MIN_LOGODDS) & ~r.word.isin(EXCLUDE | DOMAIN)]
    r = r.sort_values("log_odds", ascending=False).head(TOP_N)
    r.to_csv(TAB / "wordprint_lexicon.csv", index=False)
    print(f"AI izli {na}, 2022 izsiz {no} mesaj ({LO}-{HI} karakter)")
    print(r.to_string(index=False))


def series() -> None:
    from pyspark.sql import functions as F

    from .etl import spark_session
    words = pd.read_csv(TAB / "wordprint_lexicon.csv").word.tolist()
    rx = r"(?i)\b(" + "|".join(words) + r")\b"
    spark = spark_session("local[12]", "ghai-wordprint")
    df = (spark.read.parquet(str(COMMITS))
          .filter((F.col("actor_class") == "human") & F.col("is_distinct") & ~F.col("ai_any"))
          .withColumn("clean", F.trim(F.regexp_replace("message", r"(?im)^\s*(co-authored-by|signed-off-by|reviewed-by|change-id):.*$", "")))
          .withColumn("len", F.length("clean"))
          .withColumn("bin", F.when(F.col("len") < 80, "short").when(F.col("len") < 300, "medium").otherwise("long"))
          .withColumn("hit", F.col("clean").rlike(rx).cast("int"))
          .withColumn("ym", F.format_string("%04d-%02d", F.col("year"), F.col("month"))))
    g = df.groupBy("ym", "bin").agg(F.count("*").alias("commits"), F.sum("hit").alias("with_word")).toPandas()
    spark.stop()
    tot = g.groupby("ym")[["commits", "with_word"]].sum().reset_index().assign(bin="all")
    g = pd.concat([g, tot]).sort_values(["bin", "ym"])
    g["pct"] = (100 * g.with_word / g.commits).round(4)
    g = g[g.ym <= "2025-09"]
    g.to_csv(TAB / "wordprint_monthly.csv", index=False)
    p = g.pivot(index="ym", columns="bin", values="pct")
    print(p[p.index.str.endswith(("-01", "-06"))].to_string())


def panel() -> None:
    """Aynı repolar: hem 2023'te hem Haziran–Eylül 2025'te izsiz insan commit'i olan repolarda, uzunluk grubu
    başına pay. Repo karışımındaki değişimi (yeni projeler) ayırmak için. -> results/tables/wordprint_panel.csv"""
    from pyspark.sql import functions as F

    from .etl import spark_session
    words = pd.read_csv(TAB / "wordprint_lexicon.csv").word.tolist()
    rx = r"(?i)\b(" + "|".join(words) + r")\b"
    spark = spark_session("local[12]", "ghai-wordprint-panel")
    df = (spark.read.parquet(str(COMMITS))
          .filter((F.col("actor_class") == "human") & F.col("is_distinct") & ~F.col("ai_any"))
          .withColumn("period", F.when(F.col("year") == 2023, "2023")
                      .when((F.col("year") == 2025) & (F.col("month") >= 6), "2025-06..09"))
          .filter(F.col("period").isNotNull())
          .withColumn("clean", F.trim(F.regexp_replace("message", r"(?im)^\s*(co-authored-by|signed-off-by|reviewed-by|change-id):.*$", "")))
          .withColumn("len", F.length("clean"))
          .withColumn("bin", F.when(F.col("len") < 80, "short").when(F.col("len") < 300, "medium").otherwise("long"))
          .withColumn("hit", F.col("clean").rlike(rx).cast("int")))
    both = (df.groupBy("repo").agg(F.countDistinct("period").alias("np")).filter("np = 2").select("repo"))
    g = (df.join(both, "repo").groupBy("period", "bin")
         .agg(F.count("*").alias("commits"), F.sum("hit").alias("with_word"), F.countDistinct("repo").alias("repos"))
         .toPandas())
    spark.stop()
    g["pct"] = (100 * g.with_word / g.commits).round(4)
    g = g.sort_values(["bin", "period"])
    g.to_csv(TAB / "wordprint_panel.csv", index=False)
    print(g.to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("lexicon", "series", "panel"))
    {"lexicon": lexicon, "series": series, "panel": panel}[ap.parse_args().step]()


if __name__ == "__main__":
    main()
