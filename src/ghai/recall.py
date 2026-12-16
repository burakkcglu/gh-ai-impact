"""AI imza regex'lerinin yakalama oranı (recall), bilinen AI işlerinde.

İki doğruluk kümesi:
  aidev    AIDev-pop ajan PR'larının commit'leri (pr_timeline "committed", tam mesaj ve yazar adı; data/aidev).
           PR'ı ajan açtı; commit'lerin bir kısmını insanlar eklemiş olabilir. Bu yüzden "tüm commit'ler" alt sınır,
           "ajanın yazar adıyla" satırı ajanın kendi commit'leri.
  gharchive GH Archive Haziran–Eylül 2025: ajan dalına (refs/heads/codex/, copilot/, claude/, cursor/) push edilen
           farklı commit'ler. Dala insan da push edebilir; yine alt sınır.
Sinyaller (configs/ai_signatures.yaml): trailer = commit_message regex'lerinden herhangi biri (ana serideki ai_any);
same_tool = dalın/ajanın kendi aracının regex'i; author = commit_author_names; either = trailer veya author.
Çıktı: results/tables/recall_aidev.csv, recall_gharchive.csv, recall_author_names.csv. Kullanım: python -m ghai.recall
"""
from __future__ import annotations

import re

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from . import signals
from .sampling import ROOT

TAB = ROOT / "results" / "tables"
AGENT_TOOL = {"Claude_Code": "claude", "Copilot": "copilot", "OpenAI_Codex": "codex", "Cursor": "cursor",
              "Devin": "devin", "Google_Jules": "jules"}
AGENT_AUTHOR = {"Copilot": {"copilot-swe-agent[bot]", "copilot"}, "Devin": {"devin ai", "devin-ai-integration[bot]"},
                "Cursor": {"cursor agent"}, "Google_Jules": {"google-labs-jules[bot]"}, "Claude_Code": {"claude[bot]", "claude"}}


def flags(msg: pd.Series, author: pd.Series) -> pd.DataFrame:
    sig = signals.load("ai_signatures.yaml")
    out = pd.DataFrame(index=msg.index)
    m = msg.fillna("")
    for tool, pats in sig["commit_message"].items():  # Python re, Spark rlike ile aynı satır içi bayraklar
        rxs = [re.compile(p) for p in pats]
        out[f"t_{tool}"] = m.map(lambda s: any(r.search(s) for r in rxs))
    out["trailer"] = out.filter(like="t_").any(axis=1)
    a = author.fillna("").str.lower()
    out["author_tool"] = None
    for tool, names in sig["commit_author_names"].items():
        out.loc[a.isin(names), "author_tool"] = tool
    out["author"] = out.author_tool.notna()
    out["either"] = out.trailer | out.author
    return out


def summarize(df: pd.DataFrame, keys: list[str], tool_col: str) -> pd.DataFrame:
    df = df.copy()
    df["same_tool"] = False
    for t in df[tool_col].dropna().unique():
        if f"t_{t}" in df:
            k = df[tool_col] == t
            df.loc[k, "same_tool"] = df.loc[k, f"t_{t}"]
    g = df.groupby(keys).agg(commits=("trailer", "size"), trailer_pct=("trailer", "mean"),
                             same_tool_pct=("same_tool", "mean"), author_pct=("author", "mean"),
                             either_pct=("either", "mean"))
    for c in ("trailer_pct", "same_tool_pct", "author_pct", "either_pct"):
        g[c] = (100 * g[c]).round(2)
    return g.reset_index()


def aidev() -> None:
    d = ROOT / "data" / "aidev"
    pr = pd.read_parquet(d / "pull_request.parquet", columns=["id", "agent", "created_at"]).rename(columns={"id": "pr_id"})
    t = pd.read_parquet(d / "pr_timeline.parquet", columns=["pr_id", "event", "commit_id", "actor", "message"],
                        filters=[("event", "==", "committed")])
    t = t.drop_duplicates("commit_id").merge(pr, on="pr_id")
    t["quarter"] = pd.to_datetime(t.created_at, utc=True).dt.tz_localize(None).dt.to_period("Q").astype(str)
    t = t[t.quarter <= "2026Q1"]
    f = flags(t.message, t.actor)
    t = pd.concat([t, f], axis=1)
    t["tool"] = t.agent.map(AGENT_TOOL)
    t["by_agent"] = [a in AGENT_AUTHOR.get(g, set()) for a, g in zip(t.actor.fillna("").str.lower(), t.agent)]
    allc = summarize(t, ["agent"], "tool").assign(subset="all_commits", quarter="all")
    own = summarize(t[t.by_agent], ["agent"], "tool").assign(subset="agent_author", quarter="all")
    q = summarize(t, ["agent", "quarter"], "tool").assign(subset="all_commits")
    out = pd.concat([allc, own, q])[["subset", "agent", "quarter", "commits", "trailer_pct", "same_tool_pct",
                                     "author_pct", "either_pct"]]
    out.to_csv(TAB / "recall_aidev.csv", index=False)
    print(pd.concat([allc, own]).to_string(index=False))
    names = (t.assign(a=t.actor.fillna("").str.lower()).groupby(["agent", "a"]).size().rename("commits").reset_index()
             .sort_values(["agent", "commits"], ascending=[True, False]).groupby("agent").head(3))
    # Kişi adları yazılmaz: yalnız bot/ajan adı gibi görünen yazarlar ve geri kalanların toplamı.
    names["author_name"] = [a if re.search(r"bot|agent|devin|copilot|claude|cursor|jules|codex", a) else "(other)"
                            for a in names.a]
    names[["agent", "author_name", "commits"]].to_csv(TAB / "recall_author_names.csv", index=False)


def gharchive() -> None:
    p = ROOT / "data" / "parquet"
    mf = (pc.field("year") == 2025) & (pc.field("month") >= 6) & (pc.field("month") <= 9)
    ev = ds.dataset(p / "events", format="parquet", partitioning="hive").to_table(
        columns=["event_id", "ref"], filter=mf & (pc.field("type") == "PushEvent")).to_pandas()
    pref = signals.load("ai_signatures.yaml")["pr_branch_prefixes"]
    ev["tool"] = None
    r = ev.ref.fillna("").str.lower().str.replace("refs/heads/", "", regex=False)
    for tool, ps in pref.items():
        for x in ps:
            ev.loc[r.str.startswith(x), "tool"] = tool
    ev = ev[ev.tool.notna()]
    co = ds.dataset(p / "commits", format="parquet", partitioning="hive").to_table(
        columns=["event_id", "sha", "is_distinct", "author_name", "message"],
        filter=mf & pc.field("is_distinct") & pc.field("event_id").isin(ev.event_id.tolist())).to_pandas()
    co = co.drop_duplicates("sha").merge(ev[["event_id", "tool"]], on="event_id")
    co = pd.concat([co, flags(co.message, co.author_name)], axis=1)
    out = summarize(co, ["tool"], "tool")
    out.to_csv(TAB / "recall_gharchive.csv", index=False)
    print(out.to_string(index=False))


def main() -> None:
    aidev()
    gharchive()


if __name__ == "__main__":
    main()
