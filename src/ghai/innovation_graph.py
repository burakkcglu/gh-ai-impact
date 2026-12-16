"""GitHub Innovation Graph (resmî çeyreklik seriler) ile GH Archive push serisinin karşılaştırılması.

Amaç: GH Archive'daki 2025–2026 düşüşünün GitHub'daki gerçek aktiviteden mi yoksa GH Archive'ın olay toplamasından mı
geldiğini bağımsız bir kaynakla görmek.

Innovation Graph: github.com/github/innovationgraph, data/*.csv (CC0-1.0), revizyon data/innovation_graph/REVISION.
Ekonomi başına çeyreklik; `EU` toplam satırı (üye ülkelerle çift sayım) çıkarılır. 100'den az geliştiricili ekonomiler
yayımlanmıyor. Push'lar bot ve aşırı hacimli hesaplar hariç (datasheet).
Search API: results/tables/search_monthly_totals.csv (açılan PR'lar, çeyrek toplamı; yalnız 3 ayı tam çeyrekler).
GH Archive: results/tables/event_capture_hourly.csv (örneklem dosyası başına PushEvent; ay başına 6 saat). Ay başına
medyan, çeyrek başına ayların ortalaması. Botlar dahil (IG'den farkı). Yalnız oran/endeks olarak kullanılır.

Çıktı: results/tables/innovation_graph.csv, results/figures/fig_innovation_graph.pdf
Kullanım: python -m ghai.innovation_graph
"""
from __future__ import annotations

import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
import pandas as pd

from .plots import C, GRID, MUTED
from .sampling import ROOT

IG = ROOT / "data" / "innovation_graph"
TAB = ROOT / "results" / "tables"
FIG = ROOT / "results" / "figures"
METRICS = ["git_pushes", "developers", "repositories", "organizations"]
BASE = ("2024Q1", "2024Q4")


def main() -> None:
    parts = []
    for m in METRICS:
        d = pd.read_csv(IG / f"{m}.csv")
        d = d[d.iso2_code != "EU"]
        d["q"] = d.year.astype(str) + "Q" + d.quarter.astype(str)
        parts.append(d.groupby("q").agg(**{m: (m, "sum"), f"{m}_economies": ("iso2_code", "nunique")}))
    ig = pd.concat(parts, axis=1)

    h = pd.read_csv(TAB / "event_capture_hourly.csv")
    h = h[h.file != "file"]
    mon = h.groupby("month").agg(push_per_hour=("PushEvent", "median"), events_per_hour=("events", "median"))
    mon["q"] = [f"{m[:4]}Q{(int(m[5:7]) - 1) // 3 + 1}" for m in mon.index]
    gq = mon.groupby("q").agg(gha_push_per_hour=("push_per_hour", "mean"), gha_events_per_hour=("events_per_hour", "mean"),
                              gha_months=("push_per_hour", "size"))
    sr = pd.read_csv(TAB / "search_monthly_totals.csv")
    sr["q"] = [f"{m[:4]}Q{(int(m[5:7]) - 1) // 3 + 1}" for m in sr.month]
    sq = sr.groupby("q").agg(search_prs=("prs", "sum"), search_repos=("repos", "sum"), search_months=("prs", "size"))
    sq = sq[sq.search_months == 3]
    t = ig.join(gq, how="left").join(sq, how="left")
    base = t.loc[BASE[0]:BASE[1]]
    t["ig_push_idx"] = (100 * t.git_pushes / base.git_pushes.mean()).round(1)
    t["gha_push_idx"] = (100 * t.gha_push_per_hour / base.gha_push_per_hour.mean()).round(1)
    t["gha_over_ig_idx"] = (100 * t.gha_push_idx / t.ig_push_idx).round(1)
    t["search_pr_idx"] = (100 * t.search_prs / base.search_prs.mean()).round(1)
    t["ig_dev_qoq_pct"] = (100 * t.developers.pct_change()).round(2)
    t["ig_push_qoq_pct"] = (100 * t.git_pushes.pct_change()).round(2)
    t.index.name = "quarter"
    t.to_csv(TAB / "innovation_graph.csv")
    print(t[["git_pushes", "git_pushes_economies", "developers", "repositories", "gha_push_per_hour", "gha_months",
             "ig_push_idx", "gha_push_idx", "gha_over_ig_idx", "search_pr_idx", "ig_push_qoq_pct",
             "ig_dev_qoq_pct"]].to_string())

    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(3.5, 2.0))
    x = list(range(len(t)))
    ax.plot(x, t.ig_push_idx, color=C[0], lw=1.5, marker="o", ms=2.4, label="Innovation Graph pushes")
    ax.plot(x, t.gha_push_idx, color=C[1], lw=1.5, marker="o", ms=2.4, label="GH Archive PushEvent / hour")
    ax.plot(x, t.search_pr_idx, color=C[2], lw=1.5, marker="o", ms=2.4, label="Search API PRs opened")
    ticks = [i for i, q in enumerate(t.index) if q.endswith("Q1")]
    ax.set_xticks(ticks, [t.index[i][:4] for i in ticks])
    ax.set_ylabel(f"Index ({BASE[0][:4]} = 100)")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=GRID, lw=0.5)
    i_may = list(t.index).index("2025Q2")
    ax.axvline(i_may, color="#b3261e", lw=1.1, ls=":")
    ax.text(i_may, 1.02, "May 2025", transform=ax.get_xaxis_transform(), ha="center", fontsize=8, color=MUTED)
    ax.legend(frameon=False, loc="upper left", handlelength=1.2)
    fig.tight_layout(pad=0.4)
    fig.savefig(FIG / "fig_innovation_graph.pdf")
    fig.savefig(FIG / "fig_innovation_graph.png", dpi=200)


if __name__ == "__main__":
    main()
