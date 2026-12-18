"""Rapor figürleri (tek sütun, 3.5 inç, font >= 8 pt).

Kullanım: python -m ghai.plots [--tables results/tables] [--out results/figures]
Çıktı: fig_trends.pdf (a: insan hesaplarının aktivitesi endeksli, b: AI payları), fig_bench.pdf (bench CSV'leri varsa; caching.csv varsa 4. pano)
        fig_pr_metrics.pdf (merge oranı, PR boyutu, revert payı), fig_ablation_style.pdf (ablation_style_monthly.csv varsa), fig_model_versions.pdf (control_model_mentions.csv varsa),
        fig_review_bots.pdf (search_review_bots.csv varsa), fig_agent_files.pdf (agent_files_adoption.csv varsa)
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
    """Üst pano: yüksek hacimli hesaplar (script_accounts, main eşiği) çıkarılmış; ince çizgi çıkarılmadan önce."""
    raw = {r["month"]: r for r in rd(tables / "monthly_counts.csv") if r["scope"] == "human"}
    cnt = {r["month"]: r for r in rd(tables / "script_monthly.csv") if r["threshold"] == "main"}
    ai = rd(tables / "monthly_ai.csv")
    fig, (a, b) = plt.subplots(2, 1, figsize=(3.5, 3.5))
    months = month_range(min(cnt), max(cnt))
    for (col, lab), c in zip((("pushes", "Pushes"), ("prs_opened", "PRs opened"), ("new_repos", "New repos")), C):
        base = sum(float(cnt[m][col]) for m in months[:6]) / 6
        ys = [100 * float(cnt[m][col]) / base if m in cnt else float("nan") for m in months]
        a.plot([d(m) for m in months], ys, color=c, lw=1.5, label=lab)
        b0 = sum(float(raw[m][col]) for m in months[:6]) / 6
        a.plot([d(m) for m in months], [100 * float(raw[m][col]) / b0 if m in raw else float("nan") for m in months],
               color=c, lw=0.7, alpha=0.45, zorder=1)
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


def pr_metrics(tables: Path, out: Path) -> None:
    """İnsan PR'larında merge oranı, medyan boyut; insan commit'lerinde revert payı. İnce çizgi: yüksek hacimli hesaplar dahil."""
    mg, rv = rd(tables / "monthly_merge_filtered.csv"), rd(tables / "monthly_reverts.csv")
    al = {r["month"]: r for r in rd(tables / "monthly_ratios.csv") if r["group"] == "human"}
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 1.9))
    for ax, rows, col, full, lab, top, c in (
            (axes[0], mg, "merge_rate_filtered_pct", lambda r: r["merge_rate_pct"], "Merge rate (%)", 100, C[0]),
            (axes[1], mg, "median_pr_lines_filtered", lambda r: al[r["month"]]["median_pr_lines"], "Median PR size (lines)", 80, C[1]),
            (axes[2], rv, "revert_filtered_pct", lambda r: r["revert_pct"], "Revert commits (%)", 0.4, C[2])):
        x = [d(r["month"]) for r in rows]
        ax.plot(x, [float(full(r)) for r in rows], color=c, lw=0.7, alpha=0.45)
        ax.plot(x, [float(r[col]) for r in rows], color=c, lw=1.5)
        ax.set_title(lab, fontsize=8, pad=13)
        ax.set_ylim(0, top)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.axvline(date(2025, 5, 24), color="#b3261e", lw=1.1, ls=":")
        milestones(ax, date(2021, 1, 1), date(2025, 4, 30))
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout(pad=0.4, w_pad=0.8)
    fig.savefig(out / "fig_pr_metrics.pdf")
    fig.savefig(out / "fig_pr_metrics.png", dpi=200)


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
    """(a) süre ve veri boyutu, (b) tepe bellek: scale.csv; (c) ağır shuffle: shuffle_heavy.csv (varsa);
    (d) caching: caching.csv (varsa; aynı veride art arda sorgular, medyan ve min–max)."""
    sc = rd(bench_dir / "scale.csv")
    sh = rd(bench_dir / "shuffle_heavy.csv") if (bench_dir / "shuffle_heavy.csv").exists() else []
    ca = rd(bench_dir / "caching.csv") if (bench_dir / "caching.csv").exists() else []
    fig, axes = plt.subplots(1, 2 + bool(sh) + bool(ca), figsize=(7.16, 1.9))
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
    if ca:
        ax = axes[-1]
        labs = {"none": "None", "cache": "Mem+\ndisk", "disk_only": "Disk\nonly"}
        rs = [r for r in ca if r["mode"] in labs]
        med = [float(r["median_s"]) for r in rs]
        err = [[m - float(r["min_s"]) for m, r in zip(med, rs)], [float(r["max_s"]) - m for m, r in zip(med, rs)]]
        ax.bar(range(len(rs)), med, color=C[0], width=0.6, yerr=err, ecolor=MUTED, capsize=2, error_kw={"lw": 0.7})
        for i, r in enumerate(rs):
            ax.text(i, float(r["max_s"]) + 0.4, f"{med[i]:.1f}", ha="center", va="bottom", fontsize=8, color=INK)
        ax.set_xticks(range(len(rs)), [labs[r["mode"]] for r in rs])
        ax.set_ylabel(f"Time, {rs[0]['queries']} queries (s)")
        ax.set_xlabel("Storage level")
        ax.set_ylim(0, max(float(r["max_s"]) for r in rs) * 1.25)
        ax.grid(axis="y", color=GRID, lw=0.5)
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


def review_bots(tables: Path, out: Path, gha_end: str = "2026-02") -> None:
    """AI review: (a) GH Archive, 6 saatlik pencerede review alan PR'lar içinde AI review alanların payı;
    (b) Search API araç kırılımı, tüm açılan PR'lar içinde; (c) Search API, tüm açılan PR'lar içinde AI review alan ve
    karar review'u (onay/değişiklik isteği, `-review:none`) alan PR'lar. Search API'de `-review:none` yorum review'larını
    saymadığı için AI review alanlar onun alt kümesi değil; bu yüzden "review alanlar içinde" pay çizilmez.
    GH Archive uzatması gha_end'den sonra PR/review olaylarının çoğunu kaçırıyor (ext_coverage.csv), çizilmez.
    Kesikli: ChatGPT ve Copilot/Gemini review önizlemeleri (2025-02-25/26)."""
    gha = [r for r in rd(tables / "review_share_monthly.csv") if r["month"] <= gha_end]
    srch = rd(tables / "search_review_bots.csv")
    anyr = [r for r in srch if r["group"] == "ai_any"]
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(3.5, 5.4), gridspec_kw={"height_ratios": [1.1, 1.1, 0.8]})
    a.plot([d(r["month"]) for r in gha], [float(r["ai_pr_pct"]) for r in gha], color=C[0], lw=1.4,
           label="GH Archive (6-hour window)")
    a.set_ylabel("Reviewed PRs with\nAI review (%), GH Archive")
    a.set_xlim(date(2021, 1, 1), date(2026, 12, 15))
    a.xaxis.set_major_locator(mdates.YearLocator())
    a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    lo = date(2024, 1, 1)
    keep = ("copilot", "coderabbit", "codex", "gemini")
    pal = ("#257de0", "#f47230", "#00b894", "#f2a600")
    names = {"copilot": "Copilot", "coderabbit": "CodeRabbit", "codex": "Codex", "gemini": "Gemini"}
    for k, col in zip(keep, pal):
        rs = [r for r in srch if r["group"] == k]
        b.plot([d(r["month"]) for r in rs], [100 * int(r["prs"]) / int(r["all_prs"]) for r in rs], color=col, lw=1.4, label=names[k])
    b.set_ylabel("All new PRs with AI\nreview, by tool (%)")
    b.legend(frameon=False, ncol=2, loc="upper left", handlelength=1.2, columnspacing=1.0)
    c.plot([d(r["month"]) for r in anyr], [100 * int(r["reviewed_prs"]) / int(r["all_prs"]) for r in anyr],
           color=MUTED, lw=1.4, label="Approve/changes review")
    c.plot([d(r["month"]) for r in anyr], [100 * int(r["prs"]) / int(r["all_prs"]) for r in anyr],
           color=C[1], lw=1.4, label="AI review")
    c.set_ylabel("All new PRs (%)")
    c.set_ylim(0, 26)
    c.legend(frameon=False, ncol=2, loc="upper right", handlelength=1.2)
    for ax in (b, c):
        ax.set_xlim(lo, date(2026, 12, 15))
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    for ax in (a, b):
        ax.set_ylim(bottom=0)
    for ax in (a, b, c):
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.axvline(date(2025, 2, 26), color=MUTED, lw=0.7, ls="--", zorder=1)
    a.axvline(date(2022, 11, 30), color=MUTED, lw=0.7, ls="--", zorder=1)
    a.text(date(2022, 11, 30), 1.02, "ChatGPT", transform=a.get_xaxis_transform(), ha="center", fontsize=8, color=MUTED)
    a.text(date(2025, 2, 26), 1.02, "AI review", transform=a.get_xaxis_transform(), ha="center", fontsize=8, color=MUTED)
    fig.tight_layout(pad=0.4, h_pad=0.7)
    fig.savefig(out / "fig_review_bots.pdf")
    fig.savefig(out / "fig_review_bots.png", dpi=200)


def agent_files(tables: Path, out: Path) -> None:
    """Ajan talimat dosyası benimsemesi (agent_files_adoption.csv): ay sonuna kadar dosyayı en az bir kez eklemiş
    repoların payı, iki çerçeve ayrı panelde (ölçekleri farklı). Kesikli: Claude Code önizlemesi (2025-02-24),
    AGENTS.md (Ağustos 2025; gün belirtilmemiş, ay başına çizildi)."""
    rows = rd(tables / "agent_files_adoption.csv")
    show = (("any", "Any file", INK), ("agents_md", "AGENTS.md", "#257de0"), ("claude_md", "CLAUDE.md", "#f47230"),
            ("copilot_instructions", "copilot-instructions.md", "#00b894"), ("cursor_rules_dir", ".cursor/rules/", "#f2a600"))
    fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.3))
    for ax, (frame, title) in zip(axes, (("active", "Active repos (PR opened, Sep 2025)"),
                                         ("popular", "Top 1,000 starred repos"))):
        n = next(r["repos"] for r in rows if r["frame"] == frame)
        for k, lab, col in show:
            rs = [r for r in rows if r["frame"] == frame and r["type"] == k and r["month"] >= "2024-07"]
            ax.plot([d(r["month"]) for r in rs], [float(r["pct"]) for r in rs], color=col, lw=1.6 if k == "any" else 1.3,
                    label=lab)
        ax.set_title(f"{title}, n = {int(n):,}", fontsize=8)
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
        top = ax.get_ylim()[1]
        for day, lab in ((date(2025, 2, 24), "Claude Code"), (date(2025, 8, 1), "AGENTS.md")):
            ax.axvline(day, color=MUTED, lw=0.7, ls="--", zorder=1)
            ax.text(day, top * 0.98, lab + " ", rotation=90, ha="right", va="top", fontsize=6.5, color=MUTED)
    axes[0].set_ylabel("Repos with file (%)")
    axes[0].legend(frameon=False, loc="center left", bbox_to_anchor=(0.0, 0.42), handlelength=1.2, fontsize=7)
    fig.tight_layout(pad=0.4, w_pad=1.0)
    fig.savefig(out / "fig_agent_files.pdf")
    fig.savefig(out / "fig_agent_files.png", dpi=200)


def copilot_drop(tables: Path, out: Path) -> None:
    """Copilot ajan PR'larındaki düşüş (search_branch_prs.csv, search_agent_share.csv).
    (a) `copilot/` dalından açılan PR'lar, Copilot hesabından ve kullanıcı hesabından;
    (b) ajan dal öneklerinin tüm açılan PR'lar içindeki payı. Kesikli: Nisan 2026 plan değişiklikleri
    (blog 2026-04-27'de "geçen hafta" deniyor; ay başına çizildi), 2026-06-01 kullanım bazlı faturalama."""
    rows = rd(tables / "search_branch_prs.csv")
    allp = {r["month"]: int(r["opened"]) for r in rd(tables / "search_agent_share.csv") if r["group"] == "all"}
    lo = "2025-05"
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.16, 2.3))
    cp = [r for r in rows if r["agent"] == "copilot" and r["month"] >= lo]
    x = [d(r["month"]) for r in cp]
    a.plot(x, [int(r["prs"]) / 1000 for r in cp], color=INK, lw=1.6, label="All copilot/ PRs")
    a.plot(x, [int(float(r["by_agent_account"])) / 1000 for r in cp], color=C[0], lw=1.3, label="Opened by Copilot account")
    a.plot(x, [(int(r["prs"]) - int(float(r["by_agent_account"]))) / 1000 for r in cp], color=C[1], lw=1.3,
           label="Opened by user account")
    a.set_ylabel("PRs per month (thousands)")
    a.set_title("Copilot agent PRs (copilot/ branch)", fontsize=8)
    a.legend(frameon=False, loc="upper left", handlelength=1.2, fontsize=7)
    names = (("claude", "claude/"), ("codex", "codex/"), ("cursor", "cursor/"), ("copilot", "copilot/"), ("devin", "devin/"))
    for (k, lab), col in zip(names, ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")):
        rs = [r for r in rows if r["agent"] == k and r["month"] >= lo]
        b.plot([d(r["month"]) for r in rs], [100 * int(r["prs"]) / allp[r["month"]] for r in rs], color=col, lw=1.3,
               label=lab)
    b.set_ylabel("Share of all new PRs (%)")
    b.set_title("PRs from agent branch prefixes", fontsize=8)
    b.legend(frameon=False, loc="upper left", handlelength=1.2, fontsize=7)
    for ax in (a, b):
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
        for day in (date(2026, 4, 1), date(2026, 6, 1)):
            ax.axvline(day, color=MUTED, lw=0.7, ls="--", zorder=1)
    top = a.get_ylim()[1]
    a.text(date(2026, 3, 28), top * 0.06, "Plan changes ", rotation=90, ha="right", va="bottom", fontsize=6.5, color=MUTED)
    a.text(date(2026, 6, 5), top * 0.5, " Usage billing", rotation=90, ha="left", va="bottom", fontsize=6.5, color=MUTED)
    fig.tight_layout(pad=0.4, w_pad=1.0)
    fig.savefig(out / "fig_copilot_drop.pdf")
    fig.savefig(out / "fig_copilot_drop.png", dpi=200)


def cluster(bench_dir: Path, out: Path) -> None:
    """Azure cluster (cluster_scale.csv, 2024'ün 12 ayı, 9.07 GB gz, medyan süre).
    (a) D2as_v4 worker sayısına göre hızlanma (1 worker'a göre), kesikli: ideal doğrusal; (b) toplam 4 çekirdekte
    makine tipleri. 2 worker için ayrı koşu (d2as_x2) kullanılır; 3 ve 4 d2as_x4, 6 ve 8 d2as_x8 açılışından."""
    rows = [r for r in rd(bench_dir / "cluster_scale.csv") if r["months"] == "12"]
    t = {}
    for r in rows:
        if r["vm"] == "Standard_D2as_v4" and (int(r["workers"]) not in t or r["config"] == f"d2as_x{r['workers']}"):
            t[int(r["workers"])] = float(r["median_s"])
    w = sorted(t)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.16, 2.1), gridspec_kw={"width_ratios": [1, 1.15]})
    a.plot(w, w, color=MUTED, lw=0.9, ls="--", label="Ideal (linear)")
    a.plot(w, [t[1] / t[k] for k in w], color=C[0], lw=1.4, marker="o", ms=3, label="Measured")
    for k in w:
        a.annotate(f"{t[k]:.0f} s", (k, t[1] / t[k]), xytext=(4, -9), textcoords="offset points", fontsize=6.5, color=INK)
    a.set_xlabel("Workers (Standard_D2as_v4, 2 cores each)")
    a.set_ylabel("Speed-up vs 1 worker")
    a.set_xticks(w)
    a.set_ylim(0, 8.6)
    a.set_title("Worker scaling, 12 months of 2024 (9.07 GB)", fontsize=8)
    a.grid(axis="y", color=GRID, lw=0.5)
    a.legend(frameon=False, loc="upper left", handlelength=1.4)
    cfg = (("d2as_x2", "2 × D2as_v4\n(AMD, 8 GB)"), ("d4as_x1", "1 × D4as_v4\n(AMD, 16 GB)"),
           ("e2as_x2", "2 × E2as_v4\n(AMD, 16 GB)"), ("d2s_x2", "2 × D2s_v4\n(Intel, 8 GB)"))
    val = {r["config"]: float(r["median_s"]) for r in rows if r["config"] in dict(cfg)}
    labs = [l for k, l in cfg if k in val]
    ys = [val[k] for k, _ in cfg if k in val]
    b.bar(range(len(ys)), ys, color=C[0], width=0.6)
    for i, y in enumerate(ys):
        b.text(i, y + 3, f"{y:.0f} s", ha="center", fontsize=7, color=INK)
    b.set_xticks(range(len(ys)), labs, fontsize=6.5)
    b.set_ylabel("Median time (s)")
    b.set_title("Machine types, 4 cores in total", fontsize=8)
    b.set_ylim(0, max(ys) * 1.18)
    b.grid(axis="y", color=GRID, lw=0.5)
    fig.tight_layout(pad=0.4, w_pad=1.2)
    fig.savefig(out / "fig_cluster.pdf")
    fig.savefig(out / "fig_cluster.png", dpi=200)


def cores(bench_dir: Path, out: Path) -> None:
    """Yerel makine, çekirdek x veri boyutu (cores_scale.csv, etl_scale.csv; medyan, 3 koşu).
    (a) özet işi: süre ve girdi boyutu (Spark 1 ve 8 thread, Pandas); (b) 1 thread'e göre hızlanma,
    özet işi en büyük veride (57 ay) ve JSON.gz -> Parquet en büyük veride (12 ay); kesikli: ideal doğrusal."""
    cs, et = rd(bench_dir / "cores_scale.csv"), rd(bench_dir / "etl_scale.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.16, 2.0))
    for (eng, n), c, lab in ((("spark", "8"), C[0], "Spark, 8 threads"), (("spark", "1"), C[1], "Spark, 1 thread"),
                             (("pandas", "1"), C[2], "Pandas, 1 process")):
        rs = sorted((r for r in cs if r["engine"] == eng and r["cores"] == n), key=lambda r: float(r["input_gz_gb"]))
        x, y = [float(r["input_gz_gb"]) for r in rs], [float(r["median_s"]) / 60 for r in rs]
        a.plot(x, y, color=c, lw=1.3, marker="o", ms=2.6, label=lab)
        a.annotate(f"{y[-1]:.1f} min", (x[-1], y[-1]), xytext=(-4, 4), textcoords="offset points", ha="right", fontsize=6.5, color=INK)
    a.set_xlabel("Input (GB, gzip)")
    a.set_ylabel("Median time (min)")
    a.set_title("Summary job, 1 to 57 months", fontsize=8)
    a.set_ylim(bottom=0)
    a.grid(axis="y", color=GRID, lw=0.5)
    a.legend(frameon=False, loc="upper left", handlelength=1.2)
    th = [1, 2, 4, 8]
    b.plot(th, th, color=MUTED, lw=0.9, ls="--", label="Ideal (linear)")
    for rows, size, mk, lab in ((cs, "full", "o", "Summary job, 57 months (36.4 GB)"),
                                (et, "12", "s", "JSON.gz to Parquet, 12 months (9.1 GB)")):
        t = {int(r["cores"]): float(r["median_s"]) for r in rows if r["engine"] == "spark" and r["size"] == size}
        sp = [t[1] / t[k] for k in th]
        b.plot(th, sp, color=INK if mk == "o" else C[0], lw=1.3, marker=mk, ms=3, label=lab)
        b.annotate(f"{sp[-1]:.2f}×", (8, sp[-1]), xytext=(4, -3), textcoords="offset points", fontsize=6.5, color=INK)
    b.set_xlabel("Spark threads (local mode, 6 cores / 12 threads CPU)")
    b.set_ylabel("Speed-up vs 1 thread")
    b.set_xticks(th)
    b.set_xlim(0.6, 9.2)
    b.set_ylim(0, 8.6)
    b.set_title("Thread scaling", fontsize=8)
    b.grid(axis="y", color=GRID, lw=0.5)
    b.legend(frameon=False, loc="upper left", handlelength=1.4)
    fig.tight_layout(pad=0.4, w_pad=1.2)
    fig.savefig(out / "fig_cores.pdf")
    fig.savefig(out / "fig_cores.png", dpi=200)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", type=Path, default=ROOT / "results" / "tables")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "figures")
    ap.add_argument("--only", choices=("all", "bench", "models", "reviews", "agentfiles", "copilot", "trends"), default="all")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    bench_dir = a.tables.parent / "bench"
    if a.only in ("all", "trends"):
        trends(a.tables, a.out)
        pr_metrics(a.tables, a.out)
    if a.only == "all":
        if (a.tables / "ablation_style_monthly.csv").exists():
            ablation(a.tables, a.out)
    if a.only in ("all", "models") and (a.tables / "control_model_mentions.csv").exists():
        model_versions(a.tables, a.out)
    if a.only in ("all", "reviews") and (a.tables / "search_review_bots.csv").exists():
        review_bots(a.tables, a.out)
    if a.only in ("all", "copilot") and (a.tables / "search_branch_prs.csv").exists():
        copilot_drop(a.tables, a.out)
    if a.only in ("all", "agentfiles") and (a.tables / "agent_files_adoption.csv").exists():
        agent_files(a.tables, a.out)
    if a.only in ("all", "bench") and (bench_dir / "cluster_scale.csv").exists():
        cluster(bench_dir, a.out)
    if a.only in ("all", "bench") and (bench_dir / "scale.csv").exists():
        bench(bench_dir, a.out)
    if a.only in ("all", "bench") and (bench_dir / "cores_scale.csv").exists() and (bench_dir / "etl_scale.csv").exists():
        cores(bench_dir, a.out)


if __name__ == "__main__":
    main()
