"""Yazan × inceleyen: review alan PR'larda PR'ı kim yazdı, kim inceledi? (GH Archive, Ocak 2021 – Ekim 2025)

Girdi: data/parquet/reviews (ghai.review_bots extract). Yalnız PullRequestReviewEvent ve
PullRequestReviewCommentEvent. PR yazarı (`pr_author`) Kasım 2025'ten itibaren kırpılmış payload'da yok.

PR yazarı sınıfı (configs/bots.yaml, ghai.signals ile aynı kurallar): ai_agent / automation / other_bot / human.
Ajan tespiti yalnız hesap adına göre: kullanıcının kendi hesabıyla açılan ajan PR'ları (ör. `codex/` dalları)
burada "human" görünür. Bu yüzden ajan PR'ı sayısı alt sınırdır.

İnceleyen türü, PR başına o ay örneklem penceresinde görülen review olaylarından:
  ai     configs/review_bots.yaml ai_review listesindeki hesaplar ("Copilot" dahil: review olayında Copilot code review)
  human  "[bot]" ile bitmeyen ve "Copilot" olmayan hesaplar; PR yazarının kendi yorumları sayılmaz
  bot    diğer [bot] hesapları (AI olmayan)
Kategori: human_only, ai_only, human_and_ai, other (yalnız AI olmayan bot ya da yalnız yazarın kendisi).
Pencere 6 saat olduğu için bir PR'ın tüm review geçmişi değil, o penceredeki review'lar görülür.

Çıktı: results/tables/review_matrix.csv (ay × yazar sınıfı), review_matrix_agents.csv (ajan aracı başına).
Kullanım: python -m ghai.review_matrix
"""
from __future__ import annotations

import pandas as pd
import pyarrow.dataset as ds
import yaml

from .sampling import ROOT

TAB = ROOT / "results" / "tables"
TYPES = ("PullRequestReviewEvent", "PullRequestReviewCommentEvent")
CATS = ("human_only", "ai_only", "human_and_ai", "other")


def author_class(login: pd.Series, bots: dict) -> tuple[pd.Series, pd.Series]:
    agent = {n.lower(): t for t, ns in bots["ai_agents"].items() for n in ns}
    auto = {n.lower() for n in bots["automation"]}
    lo = login.str.lower()
    tool = lo.map(agent)
    cls = pd.Series("human", index=login.index)
    cls[lo.str.endswith(bots["other_bot_suffix"], na=False)] = "other_bot"
    cls[lo.isin(auto)] = "automation"
    cls[tool.notna()] = "ai_agent"
    cls[login.isna()] = pd.NA
    return cls, tool


def main() -> None:
    bots = yaml.safe_load((ROOT / "configs" / "bots.yaml").read_text())
    ai = {n.lower() for ns in yaml.safe_load((ROOT / "configs" / "review_bots.yaml").read_text())["ai_review"].values()
          for n in ns}
    d = ds.dataset(ROOT / "data/parquet/reviews", format="parquet", partitioning="hive").to_table(
        columns=["type", "actor", "repo_id", "pr_number", "pr_author", "month"]).to_pandas()
    d = d[d.type.isin(TYPES) & d.pr_author.notna() & d.actor.notna()]
    d = d[d.actor != d.pr_author]  # yazarın kendi yorumları inceleme sayılmaz
    d["pr"] = d.repo_id.astype("int64").astype(str) + "#" + d.pr_number.astype("Int64").astype(str)
    lo = d.actor.str.lower()
    d["rev"] = "bot"
    d.loc[~lo.str.endswith("[bot]") & (d.actor != "Copilot"), "rev"] = "human"
    d.loc[lo.isin(ai), "rev"] = "ai"
    p = d.groupby(["month", "pr"]).agg(author=("pr_author", "first"),
                                       human=("rev", lambda s: (s == "human").any()),
                                       ai=("rev", lambda s: (s == "ai").any())).reset_index()
    p["author_class"], p["agent_tool"] = author_class(p.author, bots)
    p["cat"] = "other"
    p.loc[p.human & ~p.ai, "cat"] = "human_only"
    p.loc[~p.human & p.ai, "cat"] = "ai_only"
    p.loc[p.human & p.ai, "cat"] = "human_and_ai"

    def table(keys: list[str]) -> pd.DataFrame:
        t = p.groupby(keys + ["cat"]).size().unstack(fill_value=0).reindex(columns=CATS, fill_value=0)
        t["reviewed_prs"] = t.sum(axis=1)
        for c in CATS:
            t[f"{c}_pct"] = (100 * t[c] / t.reviewed_prs).round(2)
        return t.reset_index()

    m = table(["month", "author_class"])
    m.to_csv(TAB / "review_matrix.csv", index=False)
    a = table(["month", "agent_tool"])
    a.to_csv(TAB / "review_matrix_agents.csv", index=False)
    show = m[m.month.isin(["2023-06", "2024-06", "2025-01", "2025-04", "2025-07", "2025-09", "2025-10"])]
    print(show[["month", "author_class", "reviewed_prs"] + [f"{c}_pct" for c in CATS]].to_string(index=False))
    print(a[a.month >= "2025-06"][["month", "agent_tool", "reviewed_prs"] + [f"{c}_pct" for c in CATS]].to_string(index=False))


if __name__ == "__main__":
    main()
