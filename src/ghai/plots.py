"""Rapor figürleri (tek sütun, 3.5 inç, font >= 8 pt).

Kullanım: python -m ghai.plots [--tables results/tables] [--out results/figures]
Çıktı: fig_trends.pdf (a: insan hesaplarının aktivitesi endeksli, b: AI payları), fig_bench.pdf (bench CSV'leri varsa)
        fig_ablation_style.pdf (ablation_style_monthly.csv varsa), fig_model_versions.pdf (control_model_mentions.csv varsa),
        fig_review_bots.pdf (review_tool_share.csv varsa)
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("pdf")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from . import signals
from .sampling import ROOT

C = ("#2a78d6", "#eb6834", "#1baf7a")
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#d9d8d4"
plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "axes.edgecolor": MUTED, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})


def d(m: str) -> date:
    y, mo = map(int, m.split("-"))
    return date(y, mo, 15)


def milestones(ax, lo: date, hi: date) -> None:
    """Doğrulanmış (veya ikincil kaynaklı) tarihler. Birbirine < 20 gün yakın olanlar "6-8" gibi tek etikette."""
    ms = [m for m in signals.load("milestones.yaml")["milestones"] if m["verified"] and m["date"]]
    pts = [(i + 1, date.fromisoformat(m["date"])) for i, m in enumerate(ms)]
    pts = [(n, y) for n, y in pts if lo <= y <= hi]
    groups: list[list[tuple[int, date]]] = []
    for n, y in pts:
        if groups and (y - groups[-1][-1][1]).days < 20:
            groups[-1].append((n, y))
        else:
            groups.append([(n, y)])
    for g in groups:
        for _, y in g:
            ax.axvline(y, color=MUTED, lw=0.7, ls="--", zorder=1)
        lab = str(g[0][0]) if len(g) == 1 else f"{g[0][0]}-{g[-1][0]}"
        ax.text(g[0][1], 1.02, lab, transform=ax.get_xaxis_transform(), ha="center", fontsize=8, color=MUTED)


def rd(path: Path) -> list[dict]:
    with open(path) as fh:
        return list(csv.DictReader(fh))


def month_range(a: str, z: str) -> list[str]:
    y, m = map(int, a.split("-"))
    out = []
    while f"{y}-{m:02d}" <= z:
        out.append(f"{y}-{m:02d}")
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    return out


def trends(tables: Path, out: Path) -> None:
    cnt = {r["month"]: r for r in rd(tables / "monthly_counts.csv") if r["scope"] == "human"}
    ai = rd(tables / "monthly_ai.csv")
    fig, (a, b) = plt.subplots(2, 1, figsize=(3.5, 3.5))
    months = month_range(min(cnt), max(cnt))
    for (col, lab), c in zip((("pushes", "Pushes"), ("prs_opened", "PRs opened"), ("new_repos", "New repos")), C):
        base = sum(float(cnt[m][col]) for m in months[:6]) / 6
        ys = [100 * float(cnt[m][col]) / base if m in cnt else float("nan") for m in months]
        a.plot([d(m) for m in months], ys, color=c, lw=1.5, label=lab)
    a.set_ylabel("Index\n(Jan-Jun 2021 = 100)")
    a.set_ylim(0, 300)
    a.set_xlim(date(2020, 12, 20), date(2025, 10, 5))
    a.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=1, loc="upper left", ncol=3,
             handlelength=1.2, columnspacing=0.9, borderpad=0.2)
    milestones(a, date(2021, 1, 1), date(2025, 4, 30))
    for col, lab, c in (("trailer_pct", "Commits: AI trailer", C[0]), ("trailer_or_author_pct", "Commits: trailer or AI author", C[1]),
                        ("pr_agent_pct", "PRs: agent signal", C[2])):
        b.plot([d(r["month"]) for r in ai], [float(r[col]) for r in ai], color=c, lw=1.5, marker="o", ms=2.6, label=lab)
    b.set_ylabel("Share (%)")
    b.set_xlim(date(2024, 7, 1), date(2025, 10, 5))
    b.set_ylim(-0.3, 11)
    b.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=1, loc="upper left", handlelength=1.2, borderpad=0.2)
    milestones(b, date(2024, 7, 1), date(2025, 9, 30))
    for ax in (a, b):
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.axvline(date(2025, 5, 24), color="#b3261e", lw=1.1, ls=":")
    a.xaxis.set_major_locator(mdates.YearLocator())
    a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    b.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.tight_layout(pad=0.4, h_pad=0.8)
    fig.savefig(out / "fig_trends.pdf")
    fig.savefig(out / "fig_trends.png", dpi=200)


def ablation(tables: Path, out: Path, min_n: int = 500) -> None:
    """İşaretsiz commit'lerin aylık üslubu; işaretliler yalnız n >= min_n olan aylarda."""
    rows = rd(tables / "ablation_style_monthly.csv")
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 1.9), sharex=True)
    for ax, (col, lab) in zip(axes, (("multiline_pct", "Multi-line (%)"), ("bullet_pct", "Bullet list (%)"),
                                     ("conventional_pct", "feat:/fix: prefix (%)"))):
        for grp, c, name in (("unmarked", C[0], "Unmarked"), ("marked", C[1], "AI trailer")):
            rs = [r for r in rows if r["group"] == grp and int(r["n_commits"]) >= min_n]
            ax.plot([d(r["month"]) for r in rs], [float(r[col]) for r in rs], color=c, lw=1.3,
                    marker="o" if grp == "marked" else None, ms=2.4, label=name)
        ax.set_title(lab, fontsize=8)
        ax.set_ylim(0, 100)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.axvline(date(2022, 11, 30), color=MUTED, lw=0.7, ls="--")
        ax.axvline(date(2025, 5, 22), color=MUTED, lw=0.7, ls="--")
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%y"))
    axes[0].legend(frameon=False, loc="upper left", handlelength=1.2)
    fig.tight_layout(pad=0.4, w_pad=0.8)
    fig.savefig(out / "fig_ablation_style.pdf")
    fig.savefig(out / "fig_ablation_style.png", dpi=200)


def bench(bench_dir: Path, out: Path) -> None:
    """(a) süre ve veri boyutu, (b) tepe bellek: scale.csv; (c) ağır shuffle: shuffle_heavy.csv (varsa)."""
    sc = rd(bench_dir / "scale.csv")
    sh = rd(bench_dir / "shuffle_heavy.csv") if (bench_dir / "shuffle_heavy.csv").exists() else []
    fig, axes = plt.subplots(1, 3 if sh else 2, figsize=(7.16, 1.9))
    names = {"spark12": "Spark, 12 threads", "spark1": "Spark, 1 thread", "pandas": "Pandas, 1 process"}
    for eng, c in zip(names, C):
        rs = sorted((r for r in sc if r["engine"] == eng), key=lambda r: int(r["months"]))
        if not rs:
            continue
        x = [float(r["input_gz_gb"]) for r in rs]
        axes[0].plot(x, [float(r["median_s"]) / 60 for r in rs], color=c, lw=1.3, marker="o", ms=2.6, label=names[eng])
        axes[1].plot(x, [float(r["peak_rss_gb"]) for r in rs], color=c, lw=1.3, marker="o", ms=2.6, label=names[eng])
    axes[0].set_ylabel("Median time (min)")
    axes[1].set_ylabel("Peak memory (GB)")
    for ax in axes[:2]:
        ax.set_xlabel("Input (GB, gzip)")
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID, lw=0.5)
    axes[0].legend(frameon=False, loc="upper left", handlelength=1.2)
    if sh:
        for aqe, c, lab in (("true", C[0], "AQE on"), ("false", C[1], "AQE off")):
            rs = sorted((r for r in sh if r["aqe"] == aqe), key=lambda r: int(r["shuffle_partitions"]))
            axes[2].plot([int(r["shuffle_partitions"]) for r in rs], [float(r["median_s"]) for r in rs],
                         color=c, lw=1.3, marker="o", ms=2.6, label=lab)
        axes[2].set_xscale("log")
        axes[2].set_xlabel("spark.sql.shuffle.partitions")
        axes[2].set_ylabel("Median time (s)")
        axes[2].set_ylim(bottom=0)
        axes[2].grid(axis="y", color=GRID, lw=0.5)
        axes[2].legend(frameon=False, loc="upper left", handlelength=1.2)
    fig.tight_layout(pad=0.4, w_pad=1.0)
    fig.savefig(out / "fig_bench.pdf")
    fig.savefig(out / "fig_bench.png", dpi=200)


def model_versions(tables: Path, out: Path, min_n: int = 50) -> None:
    """Kontrol repolarında AI trailer'ında adı geçen Opus sürümleri (control_model_mentions.csv).

    (a) Claude modelini sürümüyle adlandıran commit sayısı, (b) bu commit'ler içinde her Opus sürümünün payı.
    n < min_n olan aylar içi boş işaretli. Kesikli çizgiler: Opus 4.6 (2026-02-05) ve Opus 5.5 (2026-09-22).
    Renkler: referans kategorik paletin ilk altı yuvası, sabit sırada.
    """
    rows = rd(tables / "control_model_mentions.csv")
    agg: dict[tuple[str, str], int] = defaultdict(int)
    for r in rows:
        agg[(r["month"], r["model"])] += int(r["commits"])
    months = month_range("2025-12", max(m for m, _ in agg))
    n = [agg[(m, "_claude_versioned")] for m in months]
    x = [d(m) for m in months]
    opus = ("opus 4.5", "opus 4.6", "opus 4.7", "opus 4.8", "opus 5", "opus 5.5")
    pal = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17")
    fig, (a, b) = plt.subplots(2, 1, figsize=(3.5, 3.6), sharex=True, gridspec_kw={"height_ratios": [1, 2.2]})
    partial = months[-1] == date.today().isoformat()[:7]  # içinde bulunulan ay eksik
    a.bar(x, n, width=20, color=[MUTED] * (len(x) - partial) + ["white"] * partial, edgecolor=MUTED,
          hatch=[""] * (len(x) - partial) + ["////"] * partial, linewidth=0.5)
    if partial:
        a.annotate("partial", (x[-1], n[-1]), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7,
                   color=MUTED)
    a.set_ylabel("Commits")
    a.grid(axis="y", color=GRID, lw=0.5)
    for (lab, day) in (("Opus 4.6", date(2026, 2, 5)), ("Opus 5.5", date(2026, 9, 22))):
        for ax in (a, b):
            ax.axvline(day, color=MUTED, lw=0.7, ls="--", zorder=1)
        a.text(day, 1.04, lab, transform=a.get_xaxis_transform(), ha="center", fontsize=8, color=MUTED)
    for mod, c in zip(opus, pal):
        y = [100 * agg[(m, mod)] / k if k else None for m, k in zip(months, n)]
        pts = [(xi, yi, k) for xi, yi, k in zip(x, y, n) if yi is not None]
        b.plot([p[0] for p in pts], [p[1] for p in pts], color=c, lw=1.4, label=mod.replace("opus", "Opus"), zorder=3)
        for xi, yi, k in pts:
            b.plot(xi, yi, "o", ms=3.2, color=c, mfc=c if k >= min_n else "white", mew=1.0, zorder=4)
        top = max(pts, key=lambda p: p[1])
        if top[1] >= 30:
            dx = -10 if mod == "opus 4.7" else 0
            b.annotate(mod.replace("opus ", ""), (top[0], top[1]), xytext=(dx, 4), textcoords="offset points",
                       ha="right" if dx else "center", fontsize=8, color=INK)
    b.set_ylim(0, 100)
    b.set_ylabel("Share of versioned Claude mentions (%)")
    b.grid(axis="y", color=GRID, lw=0.5)
    b.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.16), handlelength=1.2, columnspacing=1.0)
    b.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.tight_layout(pad=0.4, h_pad=0.6)
    fig.savefig(out / "fig_model_versions.pdf")
    fig.savefig(out / "fig_model_versions.png", dpi=200)


def review_bots(tables: Path, out: Path) -> None:
    """(a) review alan PR'lar içinde AI review alanların payı, (b) araç başına pay (review_share_monthly.csv,
    review_tool_share.csv). Kesikli: ChatGPT, Gemini Code Assist for GitHub (2025-02-25) ve Copilot code review
    (2025-02-26) önizlemeleri; noktalı: 24 Mayıs 2025 veri kaybı (oranlar etkilenmez, sayılar etkilenir)."""
    share = rd(tables / "review_share_monthly.csv")
    tool = rd(tables / "review_tool_share.csv")
    fig, (a, b) = plt.subplots(2, 1, figsize=(3.5, 3.8), gridspec_kw={"height_ratios": [1, 1.25]})
    a.plot([d(r["month"]) for r in share], [float(r["ai_pr_pct"]) for r in share], color=C[0], lw=1.4)
    a.set_ylabel("PRs with AI review (%)")
    a.set_xlim(date(2021, 1, 1), date(2025, 10, 15))
    a.xaxis.set_major_locator(mdates.YearLocator())
    a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    lo = date(2024, 1, 1)
    keep = ("copilot", "coderabbit", "gemini", "codex")
    pal = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")
    months = sorted({r["month"] for r in tool if d(r["month"]) >= lo})
    series = {k: defaultdict(float) for k in keep + ("other",)}
    for r in tool:
        k = r["tool"] if r["tool"] in keep else "other"
        series[k][r["month"]] += float(r["pr_pct"])
    names = {"copilot": "Copilot", "coderabbit": "CodeRabbit", "gemini": "Gemini", "codex": "Codex", "other": "Other AI"}
    for (k, c) in zip(series, pal):
        ys = [series[k].get(m, 0.0) for m in months]
        b.plot([d(m) for m in months], ys, color=c, lw=1.4, label=names[k])
    b.set_ylabel("PRs reviewed by tool (%)")
    b.set_xlim(lo, date(2025, 10, 15))
    b.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    b.legend(frameon=False, ncol=3, loc="upper left", handlelength=1.2, columnspacing=1.0)
    for ax in (a, b):
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.axvline(date(2025, 2, 26), color=MUTED, lw=0.7, ls="--", zorder=1)
        ax.axvline(date(2025, 5, 24), color=MUTED, lw=0.7, ls=":", zorder=1)
    a.axvline(date(2022, 11, 30), color=MUTED, lw=0.7, ls="--", zorder=1)
    a.text(date(2022, 11, 30), 1.02, "ChatGPT", transform=a.get_xaxis_transform(), ha="center", fontsize=8, color=MUTED)
    a.text(date(2025, 2, 26), 1.02, "AI review", transform=a.get_xaxis_transform(), ha="center",
           fontsize=8, color=MUTED)
    fig.tight_layout(pad=0.4, h_pad=0.8)
    fig.savefig(out / "fig_review_bots.pdf")
    fig.savefig(out / "fig_review_bots.png", dpi=200)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", type=Path, default=ROOT / "results" / "tables")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "figures")
    ap.add_argument("--only", choices=("all", "bench", "models", "reviews"), default="all")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    bench_dir = a.tables.parent / "bench"
    if a.only == "all":
        trends(a.tables, a.out)
        if (a.tables / "ablation_style_monthly.csv").exists():
            ablation(a.tables, a.out)
    if a.only in ("all", "models") and (a.tables / "control_model_mentions.csv").exists():
        model_versions(a.tables, a.out)
    if a.only in ("all", "reviews") and (a.tables / "review_tool_share.csv").exists():
        review_bots(a.tables, a.out)
    if a.only in ("all", "bench") and (bench_dir / "scale.csv").exists():
        bench(bench_dir, a.out)


if __name__ == "__main__":
    main()
