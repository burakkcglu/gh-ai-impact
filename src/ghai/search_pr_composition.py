"""GitHub Search API: 2025-01 – 2026-11 arasında açılan PR'ların aylık bileşimi (2026 PR artışı neden oluşuyor?).

Her ay için `is:pr created:<ay>` ile birlikte durum (merge, açık, kapalı-merge-edilmemiş, draft, yorumsuz),
otomasyon hesapları (`author:app/...`), dal önekleri (`head:<önek>`, dal adının başına göre eşleşir) ve repo dili
(`language:`) sayılır. Yalnız total_count okunur. Paylar tüm PR'lara bölünür.

Dikkat: `-review:none` yalnız onay / değişiklik isteği review'larını sayar (yorum review'u sayılmaz).
`author:app/pull` 0 döndürüyor (pull[bot] aramada bu adla bulunmuyor), listede yok.
Sayılar çekildiği güne bağlıdır (hesap silme, spam temizliği); `fetched_utc` yazılır.

Kullanım: python -m ghai.search_pr_composition fetch [--start 2025-01] [--end 2026-11]
          python -m ghai.search_pr_composition summary
Çıktı: fetch → results/tables/search_pr_composition.csv (month, group, name, query, count, all_prs, pct, incomplete,
       fetched_utc); summary → tables/search_pr_growth.csv (bileşenlerin artışa katkısı), figures/fig_pr_composition.pdf

Dal önekleri dal adının başına göre eşleşir: `head:dev` `develop` ve `devin/` dallarını da, `head:main` `main-x` gibi
dalları da kapsar. Summary'de bileşenler birbirini dışlayacak biçimde seçilir (ajan önekleri; otomasyon hesapları;
konvansiyonel önekler feat/ fix/ feature/ chore/ docs/ refactor/ test/ bugfix/ hotfix/; patch-; master).
"""
from __future__ import annotations

import argparse
import csv
import subprocess
from datetime import datetime, timezone

import pandas as pd
import requests

from .sampling import ROOT
from .search_probe import get, months

OUT = ROOT / "results" / "tables" / "search_pr_composition.csv"
GROWTH = ROOT / "results" / "tables" / "search_pr_growth.csv"
FIG = ROOT / "results" / "figures"

STATE = {
    "merged": "is:merged",
    "open": "is:open",
    "closed_unmerged": "is:closed is:unmerged",
    "draft": "draft:true",
    "no_comments": "comments:0",
    "merged_no_comments": "is:merged comments:0",
    "formal_review": "-review:none",
}
AUTOMATION = {
    "dependabot": "author:app/dependabot",
    "renovate": "author:app/renovate",
    "github_actions": "author:app/github-actions",
    "pre_commit_ci": "author:app/pre-commit-ci",
}
BRANCH = {p: f"head:{p}" for p in [
    "claude/", "codex/", "cursor/", "copilot/", "devin/",            # ajan dalları
    "feat/", "fix/", "feature/", "chore/", "docs/", "refactor/", "test/", "bugfix/", "hotfix/",
    "dependabot/", "renovate/", "patch-", "main", "master", "dev", "develop",
]}
LANGUAGE = {l: f'language:"{l}"' for l in [
    "Python", "TypeScript", "JavaScript", "HTML", "Java", "Go", "C++", "Rust", "C#", "PHP", "Shell", "Jupyter Notebook",
]}
GROUPS = {"state": STATE, "automation": AUTOMATION, "branch": BRANCH, "language": LANGUAGE}


AGENT = ["claude/", "codex/", "cursor/", "copilot/", "devin/"]
CONVENTIONAL = ["feat/", "fix/", "feature/", "chore/", "docs/", "refactor/", "test/", "bugfix/", "hotfix/"]
AUTO = list(AUTOMATION)


def components(d: "pd.DataFrame") -> "pd.DataFrame":
    """Ay × bileşen sayıları (birbirini dışlayan, yaklaşık)."""
    w = d.pivot_table(index="month", columns="name", values="count", aggfunc="first")
    out = pd.DataFrame(index=w.index)
    out["all"] = w["all"]
    out["agent_branch"] = w[AGENT].sum(axis=1)
    out["automation"] = w[AUTO].sum(axis=1)
    out["conventional_branch"] = w[CONVENTIONAL].sum(axis=1)
    out["patch_branch"] = w["patch-"]
    out["master_branch"] = w["master"]
    out["other"] = out["all"] - out.drop(columns="all").sum(axis=1)
    out["merged"] = w["merged"]
    out["merged_no_comments"] = w["merged_no_comments"]
    out["closed_unmerged"] = w["closed_unmerged"]
    out["open"] = w["open"]
    out["draft"] = w["draft"]
    out["formal_review"] = w["formal_review"]
    return out


def summary() -> None:
    import matplotlib
    matplotlib.use("pdf")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    from .plots import C, GRID, INK, MUTED, d as mid

    d = pd.read_csv(OUT)
    c = components(d)
    rows = []
    for a, b in (("2025-01", "2025-09"), ("2025-09", "2026-11"), ("2025-01", "2026-11"), ("2026-03", "2026-11")):
        if a not in c.index or b not in c.index:
            continue
        delta = c.loc[b] - c.loc[a]
        for k in c.columns:
            rows.append({"from": a, "to": b, "component": k, "count_from": int(c.loc[a, k]), "count_to": int(c.loc[b, k]),
                         "delta": int(delta[k]), "share_of_growth_pct": round(100 * delta[k] / delta["all"], 2),
                         "pct_from": round(100 * c.loc[a, k] / c.loc[a, "all"], 2),
                         "pct_to": round(100 * c.loc[b, k] / c.loc[b, "all"], 2)})
    g = pd.DataFrame(rows)
    g.to_csv(GROWTH, index=False)
    if not g.empty:
        print(g[g["from"].eq("2025-09")].to_string(index=False))

    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.75))
    x = [mid(m) for m in c.index]
    a, b, e = axes
    for k, lab, col in (("all", "All PRs", INK), ("conventional_branch", "feat/, fix/, ...", C[0]),
                        ("agent_branch", "Agent branches", C[1]), ("automation", "Automation bots", C[2]),
                        ("other", "Other branches", MUTED)):
        a.plot(x, c[k] / 1e6, color=col, lw=1.6 if k == "all" else 1.3, label=lab)
    a.set_ylabel("PRs opened per month (millions)")
    a.set_title("By branch / account", fontsize=8)
    a.legend(frameon=False, loc="upper left", handlelength=1.0, fontsize=8)
    for k, lab, col in (("merged", "Merged", C[0]), ("merged_no_comments", "Merged, 0 comments", C[1]),
                        ("closed_unmerged", "Closed", C[2]), ("open", "Open", MUTED)):
        b.plot(x, 100 * c[k] / c["all"], color=col, lw=1.3, label=lab)
    b.set_ylabel("Share of PRs opened (%)")
    b.set_title("State (as of Dec 2026)", fontsize=8)
    b.set_ylim(0, 100)
    b.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, handlelength=1.0, columnspacing=0.8, fontsize=8)
    langs = d[d.group == "language"].pivot_table(index="month", columns="name", values="pct", aggfunc="first")
    top = langs.iloc[-1].sort_values(ascending=False).index[:5]
    for k, col in zip(top, ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")):
        e.plot([mid(m) for m in langs.index], langs[k], color=col, lw=1.3, label=k)
    e.set_ylabel("Share of PRs opened (%)")
    e.set_title("Repository language (top 5)", fontsize=8)
    e.set_ylim(bottom=0)
    e.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, handlelength=1.0, columnspacing=0.6, fontsize=8)
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.tight_layout(pad=0.4, w_pad=1.0)
    fig.savefig(FIG / "fig_pr_composition.pdf")
    fig.savefig(FIG / "fig_pr_composition.png", dpi=200)


def fetch(argv: list[str]) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-01")
    ap.add_argument("--end", default="2026-11")
    a = ap.parse_args(argv)
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "group", "name", "query", "count", "all_prs", "pct",
                                           "incomplete", "fetched_utc"])
        w.writeheader()
        for mon, rng in months(a.start, a.end):
            tot = get(sess, "issues", f"is:pr created:{rng}")
            n_all = tot["total_count"]
            rows = [("total", "all", "")]
            rows += [(g, k, q) for g, d in GROUPS.items() for k, q in d.items()]
            for g, k, qual in rows:
                q = f"is:pr {qual} created:{rng}".replace("  ", " ")
                d = tot if g == "total" else get(sess, "issues", q)
                w.writerow({"month": mon, "group": g, "name": k, "query": q, "count": d["total_count"],
                            "all_prs": n_all, "pct": round(100 * d["total_count"] / max(n_all, 1), 3),
                            "incomplete": d["incomplete_results"],
                            "fetched_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat()})
                fh.flush()
            print(mon, n_all, flush=True)


def main() -> None:
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "summary":
        summary()
    else:  # geriye dönük: argümansız ya da "fetch"
        fetch([x for x in sys.argv[1:] if x != "fetch"])


if __name__ == "__main__":
    main()
