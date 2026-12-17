"""Kullanıcı hesabı gibi görünen script'ler: "insan" serilerini ne kadar etkiliyor?

Bot adı taşımayan hesapların bir kısmı 6 saatlik pencerede insanın yapamayacağı kadar olay üretiyor. Hesap-ay düzeyinde eşik:
bir ayın penceresinde push, yeni repo ya da açılan PR sayısı eşiği aşan hesap o ay "yüksek hacimli" sayılır ve tüm
olayları çıkarılır. Eşikler keyfidir; üç düzeyde hesaplanır. Hesap adları tablolara yazılmaz.

Kullanım: python -m ghai.script_accounts
Çıktı (results/tables/): script_monthly.csv (ay × eşik: sayılar, çıkarılan hesap ve pay), script_ai_share.csv (AI payları),
script_milestones.csv (±6 ay farkı ve placebo yüzdeliği, eşik bazında), script_peaks.csv (zirve aylarındaki en büyük hesaplar)
"""
from __future__ import annotations

from statistics import mean

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from . import signals
from .robustness import shift
from .sampling import ROOT, load_config

P, T = ROOT / "data" / "parquet", ROOT / "results" / "tables"
# ad: (push, yeni repo, açılan PR) alt sınırları; 6 saatlik pencerede. 360 push = dakikada bir.
LEVELS = {"none": None, "loose": (720, 100, 100), "main": (360, 50, 50), "strict": (120, 20, 20)}
PEAKS = {"pushes": ["2024-01", "2024-02", "2024-03", "2024-04"], "new_repos": ["2022-10"]}


def actor_months() -> pd.DataFrame:
    ev = ds.dataset(P / "events", format="parquet", partitioning="hive")
    f = pc.field
    human = f("actor_class") == "human"
    kinds = {"pushes": f("type") == "PushEvent",
             "prs_opened": (f("type") == "PullRequestEvent") & (f("action") == "opened"),
             "new_repos": (f("type") == "CreateEvent") & (f("ref_type") == "repository")}
    out = None
    for name, cond in kinds.items():
        parts = []
        for y in range(2021, 2026):
            t = ev.to_table(columns=["month", "actor"], filter=human & cond & (f("year") == y))
            g = t.group_by(["month", "actor"]).aggregate([([], "count_all")]).to_pandas()
            g["m"] = [f"{y}-{int(x):02d}" for x in g.month]
            parts.append(g[["m", "actor", "count_all"]].rename(columns={"count_all": name}))
        d = pd.concat(parts)
        out = d if out is None else out.merge(d, on=["m", "actor"], how="outer")
    return out.fillna(0)


def flag(am: pd.DataFrame, lv: tuple[int, int, int] | None) -> pd.Series:
    if lv is None:
        return pd.Series(False, index=am.index)
    return (am.pushes >= lv[0]) | (am.new_repos >= lv[1]) | (am.prs_opened >= lv[2])


def monthly(am: pd.DataFrame, end: str, excl: set[str]) -> pd.DataFrame:
    rows = []
    tot = am.groupby("m")[["pushes", "prs_opened", "new_repos"]].sum()
    for name, lv in LEVELS.items():
        x = flag(am, lv)
        kept = am[~x].groupby("m")[["pushes", "prs_opened", "new_repos"]].sum()
        n = am[x].groupby("m").size()
        for m in tot.index:
            if m > end or m in excl:
                continue
            rows.append({"month": m, "threshold": name, "accounts_removed": int(n.get(m, 0)),
                         **{k: int(kept.loc[m, k]) for k in tot},
                         **{f"{k}_removed_pct": round(100 * (1 - kept.loc[m, k] / tot.loc[m, k]), 2) for k in tot}})
    return pd.DataFrame(rows)


def milestones(mo: pd.DataFrame) -> pd.DataFrame:
    ms = [m for m in signals.load("milestones.yaml")["milestones"] if m["verified"] and m["date"]]

    def diff(s: dict[str, float], m0: str) -> float | None:
        pre, post = [s.get(shift(m0, -k)) for k in range(1, 7)], [s.get(shift(m0, k)) for k in range(1, 7)]
        return None if None in pre + post else 100 * (mean(post) / mean(pre) - 1)
    rows = []
    for name, g in mo.groupby("threshold", sort=False):
        for k in ("pushes", "prs_opened", "new_repos"):
            s = g.set_index("month")[k].to_dict()
            pl = np.array([v for v in (diff(s, m) for m in s) if v is not None])
            base = mean(s[f"2021-{i:02d}"] for i in range(1, 7))
            idx = 100 * mean(s[f"2025-{i:02d}"] for i in (2, 3, 4)) / base
            for x in ms:
                v = diff(s, x["date"][:7])
                if v is not None:
                    rows.append({"threshold": name, "metric": k, "milestone": x["label"], "change_pct": round(v, 2),
                                 "placebo_n": len(pl), "placebo_p05": round(float(np.percentile(pl, 5)), 2),
                                 "placebo_median": round(float(np.median(pl)), 2), "placebo_p95": round(float(np.percentile(pl, 95)), 2),
                                 "percentile": round(100 * float((pl < v).mean() + 0.5 * (pl == v).mean()), 1),
                                 "index_FebApr2025_vs_JanJun2021": round(idx, 1)})
    return pd.DataFrame(rows)


def ai_share(am: pd.DataFrame) -> pd.DataFrame:
    """AI imzalı commit ve ajan PR payı, insan hesaplarında; yüksek hacimli hesaplar dahil / hariç (2025)."""
    f = pc.field
    co = ds.dataset(P / "commits", format="parquet", partitioning="hive")
    t = co.to_table(columns=["month", "actor", "ai_any"], filter=(f("year") == 2025) & f("is_distinct") & (f("actor_class") == "human"))
    c = t.to_pandas().groupby(["month", "actor"]).ai_any.agg(["size", "sum"]).reset_index()
    ev = ds.dataset(P / "events", format="parquet", partitioning="hive")
    t = ev.to_table(columns=["month", "actor", "pr_branch_tool", "pr_agent_login_tool"],
                    filter=(f("year") == 2025) & (f("type") == "PullRequestEvent") & (f("action") == "opened") & (f("actor_class") == "human"))
    q = t.to_pandas()
    q["ag"] = q.pr_branch_tool.notna() | q.pr_agent_login_tool.notna()
    q = q.groupby(["month", "actor"]).ag.agg(["size", "sum"]).reset_index()
    rows = []
    for name, lv in LEVELS.items():
        bad = am[flag(am, lv)]
        keys = set(zip(bad.m, bad.actor))
        for lab, d in (("ai_commit", c), ("agent_pr", q)):
            k = [(f"2025-{int(m):02d}", a) in keys for m, a in zip(d.month, d.actor)]
            g = d[~np.array(k)].groupby("month")[["size", "sum"]].sum()
            rows += [{"month": f"2025-{int(m):02d}", "threshold": name, "metric": lab, "n": int(r["size"]), "marked": int(r["sum"]),
                      "pct": round(100 * r["sum"] / r["size"], 4)} for m, r in g.iterrows()]
    return pd.DataFrame(rows)


def peaks(am: pd.DataFrame) -> pd.DataFrame:
    """Zirve aylarında en büyük 10 hesap: kaç repoya, commit'lerinin kaçı aynı mesaj (adlar yazılmaz)."""
    f = pc.field
    ev = ds.dataset(P / "events", format="parquet", partitioning="hive")
    co = ds.dataset(P / "commits", format="parquet", partitioning="hive")
    rows = []
    for k, ms in PEAKS.items():
        for m in ms:
            y, mo = int(m[:4]), int(m[5:])
            top = am[am.m == m].nlargest(10, k)
            names = top.actor.tolist()
            here = (f("year") == y) & (f("month") == mo) & f("actor").isin(names)
            e = ev.to_table(columns=["actor", "repo"], filter=here & (f("type") == ("PushEvent" if k == "pushes" else "CreateEvent"))).to_pandas()
            c = co.to_table(columns=["actor", "message"], filter=here).to_pandas()
            total = am[am.m == m][k].sum()
            for i, (a, v) in enumerate(zip(names, top[k]), 1):
                msg = c[c.actor == a].message
                rows.append({"month": m, "metric": k, "rank": i, "events": int(v), "share_pct": round(100 * v / total, 2),
                             "repos": int(e[e.actor == a].repo.nunique()), "commits": len(msg),
                             "top_message_pct": round(100 * msg.value_counts(normalize=True).iloc[0], 1) if len(msg) else ""})
    return pd.DataFrame(rows)


def main() -> None:
    cfg = load_config()
    am = actor_months()
    mo = monthly(am, cfg["report_windows"]["absolute_end"], set(cfg.get("exclude_months_absolute", [])))
    mo.to_csv(T / "script_monthly.csv", index=False)
    ms = milestones(mo)
    ms.to_csv(T / "script_milestones.csv", index=False)
    ai = ai_share(am)
    ai.to_csv(T / "script_ai_share.csv", index=False)
    pk = peaks(am)
    pk.to_csv(T / "script_peaks.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 300)
    print(mo[mo.month.isin(["2021-03", "2022-09", "2022-10", "2022-11", "2023-12", "2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2025-03", "2025-04"])].to_string(index=False))
    print(ms.to_string(index=False))
    print(ai[ai.month.isin(["2025-06", "2025-09"])].to_string(index=False))
    print(pk.to_string(index=False))


if __name__ == "__main__":
    main()
