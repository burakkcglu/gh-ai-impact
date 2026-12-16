"""AIDev v5, AIDev-pop alt kümesi (100+ yıldızlı repolar): ajan PR'larının sonucu ve kim inceliyor?

Veri: data/aidev/ (git dışı; revizyon data/aidev/REVISION, indirme logs/aidev_download.log).
Kaynak: https://huggingface.co/datasets/hao-li/AIDev (CC BY 4.0). AIDev ajan PR'larını GitHub Search API ile toplar
(ör. `head:codex/`); bu yüzden aylık sayıları bizim Search API serilerinden bağımsız değil ve burada kullanılmıyor.
Burada yalnız PR başına yaşam döngüsü: merge, süreler, review.

Eşit gözlem süresi: Şubat 2026 sonuna kadar açılan PR'lar (veri 2026-03-31'de kesiliyor); her PR için açılıştan sonraki
30 gün. Review'lar da 30 günle sınırlı (Ekim 2026'daki yeniden toplama sonradan gelen yorumları da içeriyor).
İnceleyen türü:
  human  user_type "User" ve PR'ın yazarı değil
  ai     configs/review_bots.yaml ai_review listesinde
  self   ajanın kendi hesabı (ör. Copilot PR'larında copilot-swe-agent[bot]); sayılmaz
  bot    diğer bot hesapları
Çıktı: results/tables/aidev_outcomes.csv (ajan × çeyrek), aidev_review_mix.csv (ajan × inceleme kategorisi).
Kullanım: python -m ghai.aidev
"""
from __future__ import annotations

import pandas as pd
import yaml

from .sampling import ROOT

D = ROOT / "data" / "aidev"
TAB = ROOT / "results" / "tables"
WINDOW = pd.Timedelta(30, unit="D")
LAST = "2026-02-28T23:59:59Z"
SELF = {"Copilot": {"copilot-swe-agent[bot]", "copilot"}, "Devin": {"devin-ai-integration[bot]"},
        "Google_Jules": {"google-labs-jules[bot]"}, "Claude_Code": {"claude[bot]"}, "Cursor": {"cursor[bot]"}}


def main() -> None:
    ai = {n.lower() for ns in yaml.safe_load((ROOT / "configs" / "review_bots.yaml").read_text())["ai_review"].values()
          for n in ns}
    pr = pd.read_parquet(D / "pull_request.parquet", columns=["id", "agent", "user", "created_at", "merged_at", "closed_at"])
    pr = pr[pr.created_at <= LAST].copy()
    for c in ("created_at", "merged_at", "closed_at"):
        pr[c] = pd.to_datetime(pr[c], utc=True)
    pr["merged30"] = (pr.merged_at - pr.created_at) <= WINDOW
    pr["closed30"] = (pr.closed_at - pr.created_at) <= WINDOW
    pr["hours_to_merge"] = (pr.merged_at - pr.created_at).dt.total_seconds() / 3600
    rv = pd.read_parquet(D / "pr_reviews.parquet", columns=["pr_id", "user", "user_type", "submitted_at"])
    rv = rv.merge(pr[["id", "agent", "user", "created_at"]].rename(columns={"id": "pr_id", "user": "author"}), on="pr_id")
    rv["submitted_at"] = pd.to_datetime(rv.submitted_at, utc=True)
    rv = rv[(rv.submitted_at - rv.created_at) <= WINDOW]
    lo = rv.user.fillna("").str.lower()
    selfm = [lo.iloc[i] in {s.lower() for s in SELF.get(a, set())} for i, a in enumerate(rv.agent)]
    rv["kind"] = "bot"
    rv.loc[(rv.user_type == "User") & (rv.user != rv.author), "kind"] = "human"
    rv.loc[lo.isin(ai), "kind"] = "ai"
    rv.loc[selfm, "kind"] = "self"
    rv.loc[(rv.user_type == "User") & (rv.user == rv.author), "kind"] = "self"
    first_h = rv[rv.kind == "human"].groupby("pr_id").submitted_at.min()
    has = rv[rv.kind.isin(["human", "ai"])].groupby(["pr_id", "kind"]).size().unstack(fill_value=0)
    pr = pr.join(has.reindex(columns=["human", "ai"], fill_value=0).gt(0), on="id").fillna({"human": False, "ai": False})
    pr["hours_to_first_human"] = (pr.id.map(first_h) - pr.created_at).dt.total_seconds() / 3600
    pr["review"] = "none"
    pr.loc[pr.human & ~pr.ai, "review"] = "human_only"
    pr.loc[~pr.human & pr.ai, "review"] = "ai_only"
    pr.loc[pr.human & pr.ai, "review"] = "human_and_ai"
    pr["quarter"] = pr.created_at.dt.tz_localize(None).dt.to_period("Q").astype(str)
    o = pr.groupby(["agent", "quarter"]).agg(
        prs=("id", "size"), merged30_pct=("merged30", lambda s: 100 * s.mean()),
        closed30_pct=("closed30", lambda s: 100 * s.mean()),
        median_hours_to_merge=("hours_to_merge", "median"),
        human_review_pct=("human", lambda s: 100 * s.mean()), ai_review_pct=("ai", lambda s: 100 * s.mean()),
        median_hours_to_first_human=("hours_to_first_human", "median")).round(2).reset_index()
    o.to_csv(TAB / "aidev_outcomes.csv", index=False)
    m = pr.groupby(["agent", "review"]).agg(prs=("id", "size"), merged30_pct=("merged30", lambda s: 100 * s.mean()),
                                            median_hours_to_merge=("hours_to_merge", "median")).round(2).reset_index()
    m["share_pct"] = (100 * m.prs / m.groupby("agent").prs.transform("sum")).round(2)
    m.to_csv(TAB / "aidev_review_mix.csv", index=False)
    tot = pr.groupby("agent").agg(prs=("id", "size"), merged30_pct=("merged30", lambda s: 100 * s.mean()),
                                  median_hours_to_merge=("hours_to_merge", "median"),
                                  human_review_pct=("human", lambda s: 100 * s.mean()),
                                  ai_review_pct=("ai", lambda s: 100 * s.mean()),
                                  median_hours_to_first_human=("hours_to_first_human", "median")).round(2)
    print(tot.to_string())
    print(m.pivot(index="agent", columns="review", values="share_pct").to_string())
    print(m.pivot(index="agent", columns="review", values="merged30_pct").to_string())


if __name__ == "__main__":
    main()
