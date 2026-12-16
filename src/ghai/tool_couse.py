"""AI araçlarının aynı repoda birlikte kullanımı.

files     Ajan talimat dosyaları (`ghai.agent_files` çıktısı `tables/agent_files_repos.csv`): repo başına kaç tür,
          ikili birliktelik, en sık kombinasyonlar, CLAUDE.md ile AGENTS.md'nin ekleniş sırası.
          Bir tür, repoda bugün varsa ya da ilk ekleme tarihi bulunduysa (bugün silinmiş olsa bile) "var" sayılır.
trailers  GH Archive örneklemi, Haziran – Eylül 2025: aynı repoda birden çok AI aracının izi
          (commit trailer'ı ya da ajan yazar adı, `ai_*` / `ai_author_tool`; ai_gemini güncel regex'le yeniden süzülür; PR dal öneki ya da ajan hesabı,
          `pr_branch_tool` / `pr_agent_login_tool`). 6 saatlik pencerelerde görülen; gerçek birliktelik daha yüksek.

Çıktı: results/tables/agent_files_cooccurrence.csv, agent_files_combos.csv, agent_files_order.csv,
       trailer_couse.csv. Kullanım: python -m ghai.tool_couse {files,trailers}
"""
from __future__ import annotations

import argparse
import re
from itertools import combinations

import pandas as pd
import pyarrow.dataset as ds

from . import signals
from .sampling import ROOT

TAB = ROOT / "results" / "tables"
TYPES = ["agents_md", "claude_md", "copilot_instructions", "cursor_rules_dir", "cursorrules", "gemini_md"]
TOOLS = ["claude", "copilot", "cursor", "codex", "devin", "gemini", "jules", "aider"]


def files() -> None:
    r = pd.read_csv(TAB / "agent_files_repos.csv")
    r = r[r["exists"] & ~r["empty"].astype(bool)].copy()
    for k in TYPES:
        r[k] = (r[f"{k}_now"] > 0) | r[f"{k}_first"].notna()
    # Cursor'un iki biçimi tek araç sayılır (araç düzeyi), dosya düzeyi tablolar ayrı türleri korur
    r["n_types"] = r[TYPES].sum(axis=1)
    tool = pd.DataFrame({"codex_agents": r.agents_md, "claude": r.claude_md, "copilot": r.copilot_instructions,
                         "cursor": r.cursor_rules_dir | r.cursorrules, "gemini": r.gemini_md})
    r["n_tools"] = tool.sum(axis=1)
    co, combos, order = [], [], []
    for f, g in r.groupby("frame"):
        anyf = g[g.n_types > 0]
        for n in (1, 2, 3):
            co.append({"frame": f, "a": "n_tools", "b": f">={n}" if n == 3 else str(n), "repos_a": len(anyf),
                       "repos_both": int((anyf.n_tools >= 3).sum() if n == 3 else (anyf.n_tools == n).sum()),
                       "pct_of_a": round(100 * ((anyf.n_tools >= 3) if n == 3 else (anyf.n_tools == n)).mean(), 2)})
        for a in TYPES:
            for b in TYPES:
                if a == b:
                    continue
                na = int(g[a].sum())
                nb = int((g[a] & g[b]).sum())
                co.append({"frame": f, "a": a, "b": b, "repos_a": na, "repos_both": nb,
                           "pct_of_a": round(100 * nb / na, 2) if na else ""})
        key = anyf[TYPES].apply(lambda s: "+".join(k for k in TYPES if s[k]), axis=1)
        vc = key.value_counts()
        for k, n in vc.items():
            combos.append({"frame": f, "combo": k, "repos": int(n), "pct_of_any": round(100 * n / len(anyf), 2)})
        # CLAUDE.md ve AGENTS.md: hangisi önce?
        both = g[g.claude_md & g.agents_md].copy()
        ca, aa = pd.to_datetime(both.claude_md_first), pd.to_datetime(both.agents_md_first)
        dated = both[ca.notna() & aa.notna()]
        ca, aa = ca[dated.index], aa[dated.index]
        gap = (aa - ca).dt.days
        order += [
            {"frame": f, "metric": "repos_both", "value": len(both)},
            {"frame": f, "metric": "repos_both_dated", "value": len(dated)},
            {"frame": f, "metric": "claude_first_pct", "value": round(100 * (gap > 0).mean(), 2)},
            {"frame": f, "metric": "agents_first_pct", "value": round(100 * (gap < 0).mean(), 2)},
            {"frame": f, "metric": "same_day_pct", "value": round(100 * (gap == 0).mean(), 2)},
            {"frame": f, "metric": "median_gap_days_claude_first", "value": gap[gap > 0].median()},
            {"frame": f, "metric": "median_gap_days_agents_first", "value": gap[gap < 0].abs().median()},
            # CLAUDE.md önce eklenmiş ve bugün kökte/alt klasörde yok: AGENTS.md'ye geçiş adayı
            {"frame": f, "metric": "claude_first_then_claude_gone_pct",
             "value": round(100 * ((gap > 0) & (dated.claude_md_now == 0)).sum() / max((gap > 0).sum(), 1), 2)},
            {"frame": f, "metric": "agents_first_then_agents_gone_pct",
             "value": round(100 * ((gap < 0) & (dated.agents_md_now == 0)).sum() / max((gap < 0).sum(), 1), 2)},
        ]
        # Ekleme yılına göre (CLAUDE.md'li repolarda sonradan AGENTS.md eklenme oranı)
        cm = g[g.claude_md & g.claude_md_first.notna()]
        for half, sub in cm.groupby(pd.to_datetime(cm.claude_md_first).dt.to_period("Q").astype(str)):
            order.append({"frame": f, "metric": f"claude_md_{half}_also_agents_pct",
                          "value": round(100 * sub.agents_md.mean(), 2), "n": len(sub)})
    pd.DataFrame(co).to_csv(TAB / "agent_files_cooccurrence.csv", index=False)
    pd.DataFrame(combos).to_csv(TAB / "agent_files_combos.csv", index=False)
    pd.DataFrame(order).to_csv(TAB / "agent_files_order.csv", index=False)
    print(pd.DataFrame(co).query("a == 'n_tools'").to_string(index=False))
    print(pd.DataFrame(combos).groupby("frame").head(8).to_string(index=False))
    print(pd.DataFrame(order).to_string(index=False))


def trailers() -> None:
    base = ROOT / "data" / "parquet"
    cm = ds.dataset(base / "commits", format="parquet", partitioning="hive")
    flt = (ds.field("year") == 2025) & ds.field("month").isin([6, 7, 8, 9])
    c = cm.to_table(filter=flt, columns=["repo", "month", "message"] + [f"ai_{t}" for t in TOOLS] + ["ai_author_tool"]
                    ).to_pandas()
    # ETL'deki ai_gemini eski regex'le hesaplandı (aider satırlarını da sayıyordu); güncel config ile yeniden süz.
    gem = re.compile(signals.load("ai_signatures.yaml")["commit_message"]["gemini"][0])
    c["ai_gemini"] = c.ai_gemini & c.message.fillna("").map(lambda m: bool(gem.search(m)))
    c = c[c[[f"ai_{t}" for t in TOOLS]].any(axis=1) | c.ai_author_tool.notna()]
    rows = []
    for t in TOOLS:
        rows.append(c.loc[c[f"ai_{t}"], ["repo"]].assign(tool=t, src="commit"))
    rows.append(c.loc[c.ai_author_tool.notna(), ["repo", "ai_author_tool"]].rename(columns={"ai_author_tool": "tool"})
                .assign(src="commit"))
    ev = ds.dataset(base / "events", format="parquet", partitioning="hive")
    e = ev.to_table(filter=flt & (ds.field("type") == "PullRequestEvent") & (ds.field("action") == "opened"),
                    columns=["repo", "pr_branch_tool", "pr_agent_login_tool"]).to_pandas()
    for col in ("pr_branch_tool", "pr_agent_login_tool"):
        rows.append(e.loc[e[col].notna(), ["repo", col]].rename(columns={col: "tool"}).assign(src="pr"))
    x = pd.concat(rows).drop_duplicates(["repo", "tool", "src"])
    per = x.groupby("repo").tool.agg(lambda s: "+".join(sorted(set(s))))
    n_tools = x.groupby("repo").tool.nunique()
    out = [{"metric": "repos_with_ai_trace", "value": len(per), "n": len(per)}]
    for n in (1, 2, 3):
        k = (n_tools >= 3).sum() if n == 3 else (n_tools == n).sum()
        out.append({"metric": f"repos_tools_{'>=3' if n == 3 else n}", "value": int(k),
                    "n": round(100 * k / len(per), 2)})
    for combo, k in per[n_tools >= 2].value_counts().head(10).items():
        out.append({"metric": f"combo_{combo}", "value": int(k), "n": round(100 * k / len(per), 2)})
    tools_present = sorted(x.tool.unique())
    for t in tools_present:
        has = set(x.repo[x.tool == t])
        other = set(x.repo[(x.tool != t) & x.repo.isin(has)])
        out.append({"metric": f"tool_{t}_repos", "value": len(has),
                    "n": round(100 * len(other) / len(has), 2) if has else ""})
    df = pd.DataFrame(out)
    df.to_csv(TAB / "trailer_couse.csv", index=False)
    print(df.to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("files", "trailers"))
    a = ap.parse_args()
    {"files": files, "trailers": trailers}[a.step]()


if __name__ == "__main__":
    main()
