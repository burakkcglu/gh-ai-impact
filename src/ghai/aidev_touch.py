"""AIDev-pop: insanlar ajan PR'larına ne kadar dokunuyor? (commit, yorum, review, force-push, Copilot'a yeniden iş verme)

Veri ve pencere `ghai.aidev` ile aynı: Şubat 2026 sonuna kadar açılan PR'lar; zaman damgalı olaylar (yorum, review,
force-push, copilot_work_started) açılıştan sonraki 30 günle sınırlı. Commit olaylarında zaman yok (`created_at` boş),
bu yüzden commit'ler PR'daki tüm commit'ler.

Commit yazarı (`actor` = git yazar adı) sınıfları:
  agent   ajanın kendi yazar adı (ghai.recall.AGENT_AUTHOR)
  bot     adı [bot] / bot / -ci ile biten
  human   diğerleri
Codex ve Claude Code'da ajanın ayrı yazar adı yok (commit'ler kullanıcının adıyla), bu iki ajan için insan commit'i
ölçülemez; yalnız commit sayısı ve Claude imzası (trailer) payı verilir.
"Diğer insan": PR'ın yazarı olmayan, bot olmayan, ajan hesabı olmayan kullanıcı (yorum, review, force-push).
Copilot'ta PR'ı açan hesap bot; isteği yapan kişi ilk `copilot_work_started` olayının actor'ü, o da "diğer insan"dan
çıkarılır. Kişi adları tablolara yazılmaz.

Çıktı: results/tables/aidev_human_touch.csv (ajan × ölçü), aidev_human_touch_merge.csv (ajan × dokunuş × merge).
Kullanım: python -m ghai.aidev_touch
"""
from __future__ import annotations

import re

import pandas as pd
import yaml

from .aidev import D, LAST, SELF, TAB, WINDOW
from .recall import AGENT_AUTHOR
from .sampling import ROOT

BOT = r"(?:\[bot\]|bot|-ci)$"
MERGE = r"^(?:Merge (?:branch|remote-tracking branch|pull request)|Merge .* into )"
NO_AGENT_AUTHOR = {"OpenAI_Codex", "Claude_Code"}
KINDS = ("agent", "bot", "human", "human_merge", "unknown")
CLAUDE_TRAILER = re.compile(r"(?im)^\s*co-authored-by:\s*claude\b|noreply@anthropic\.com|generated with \[?claude code")


def is_bot(s: pd.Series) -> pd.Series:
    return s.fillna("").str.lower().str.strip().str.contains(BOT)


def main() -> None:
    ai_rev = {n.lower() for ns in yaml.safe_load((ROOT / "configs" / "review_bots.yaml").read_text())["ai_review"].values()
              for n in ns}
    pr = pd.read_parquet(D / "pull_request.parquet", columns=["id", "agent", "user", "created_at", "merged_at"])
    pr = pr[pr.created_at <= LAST].copy()
    for c in ("created_at", "merged_at"):
        pr[c] = pd.to_datetime(pr[c], utc=True)
    pr["merged30"] = (pr.merged_at - pr.created_at) <= WINDOW
    pr = pr.rename(columns={"id": "pr_id", "user": "author"}).set_index("pr_id")
    agent_logins = {a: {s.lower() for s in SELF.get(a, set())} for a in pr.agent.unique()}

    t = pd.read_parquet(D / "pr_timeline.parquet", columns=["pr_id", "event", "actor", "created_at", "message"],
                        filters=[("event", "in", ["committed", "commented", "head_ref_force_pushed",
                                                  "copilot_work_started"])])
    t = t[t.pr_id.isin(pr.index)]
    t = t.join(pr[["agent", "author", "created_at"]].rename(columns={"created_at": "pr_created"}), on="pr_id")
    lo = t.actor.fillna("").str.lower().str.strip()

    # Commit'ler
    c = t[t.event == "committed"].copy()
    clo = lo[c.index]
    c["kind"] = "human"
    c.loc[is_bot(c.actor), "kind"] = "bot"
    c.loc[[a in AGENT_AUTHOR.get(g, set()) for a, g in zip(clo, c.agent)], "kind"] = "agent"
    c.loc[(c.kind == "human") & c.message.fillna("").str.contains(MERGE), "kind"] = "human_merge"
    c.loc[c.agent.isin(NO_AGENT_AUTHOR) & c.kind.isin(["human", "human_merge"]), "kind"] = "unknown"
    c["claude_trailer"] = c.message.fillna("").str.contains(CLAUDE_TRAILER)
    pc = c.groupby(["pr_id", "kind"]).size().unstack(fill_value=0)
    for k in KINDS:
        if k not in pc:
            pc[k] = 0
    pr = pr.join(pc[list(KINDS)].add_prefix("c_")).fillna({f"c_{k}": 0 for k in KINDS})
    pr["commits"] = pr[[f"c_{k}" for k in KINDS]].sum(axis=1)
    pr["human_commit"] = pr.c_human > 0

    # Zaman damgalı olaylar (30 gün)
    e = t[t.event != "committed"].copy()
    e["ts"] = pd.to_datetime(e.created_at, utc=True, errors="coerce")
    e = e[(e.ts - e.pr_created) <= WINDOW]
    elo = lo[e.index]
    requester = (e[e.event == "copilot_work_started"].sort_values("ts").groupby("pr_id").actor.first()
                 .str.lower())
    e["req"] = e.pr_id.map(requester).fillna("")
    other = (~is_bot(e.actor) & (elo != e.author.fillna("").str.lower()) & (elo != e.req)
             & ~pd.Series([a in agent_logins.get(g, set()) for a, g in zip(elo, e.agent)], index=e.index)
             & ~elo.isin(ai_rev))
    pr["other_human_comment"] = pr.index.isin(e[(e.event == "commented") & other].pr_id)
    # Force-push: yalnız PR'ı bot hesabı açtıysa (Copilot, Devin, Jules); kullanıcı hesabıyla açılan PR'larda ajan da
    # kullanıcı adına push ediyor, ayrılamıyor.
    bot_pr = set(pr.index[is_bot(pr.author) | (pr.author.str.lower() == "copilot")])
    pr["bot_pr"] = pr.index.isin(list(bot_pr))
    pr["human_force_push"] = pr.index.isin(e[(e.event == "head_ref_force_pushed") & ~is_bot(e.actor)
                                             & ~pd.Series([a in agent_logins.get(g, set()) for a, g in zip(elo, e.agent)],
                                                          index=e.index)].pr_id)
    ws = e[e.event == "copilot_work_started"].groupby("pr_id").size()
    pr["copilot_runs"] = pr.index.map(ws).fillna(0)

    rv = pd.read_parquet(D / "pr_reviews.parquet", columns=["pr_id", "user", "user_type", "submitted_at"])
    rv = rv[rv.pr_id.isin(pr.index)].join(pr[["agent", "author", "created_at"]], on="pr_id")
    rv = rv[(pd.to_datetime(rv.submitted_at, utc=True) - rv.created_at) <= WINDOW]
    rlo = rv.user.fillna("").str.lower()
    rv["req"] = rv.pr_id.map(requester).fillna("")
    hr = rv[(rv.user_type == "User") & (rv.user != rv.author) & ~rlo.isin(ai_rev) & (rlo != rv.req)
            & ~pd.Series([a in agent_logins.get(g, set()) for a, g in zip(rlo, rv.agent)], index=rv.index)]
    pr["other_human_review"] = pr.index.isin(hr.pr_id)
    pr["other_human_any"] = pr.other_human_comment | pr.other_human_review
    pr["any_human_edit"] = pr.human_commit | pr.human_force_push

    def pct(s: pd.Series) -> float:
        return round(100 * s.mean(), 2)

    rows = []
    for ag, g in pr.groupby("agent"):
        measurable = ag not in NO_AGENT_AUTHOR
        cm = g[g.commits > 0]
        tot_c = cm[[f"c_{k}" for k in KINDS]].sum()
        bp = g[g.bot_pr]
        r = {"agent": ag, "prs": len(g), "prs_with_commits": len(cm),
             "median_commits": cm.commits.median(),
             "commit_share_agent_pct": round(100 * tot_c.c_agent / tot_c.sum(), 2) if measurable else "",
             "commit_share_human_pct": round(100 * tot_c.c_human / tot_c.sum(), 2) if measurable else "",
             "commit_share_human_merge_pct": round(100 * tot_c.c_human_merge / tot_c.sum(), 2) if measurable else "",
             "commit_share_bot_pct": round(100 * tot_c.c_bot / tot_c.sum(), 2),
             "pr_human_any_commit_pct": pct((cm.c_human + cm.c_human_merge) > 0) if measurable else "",
             "pr_human_commit_pct": pct(cm.human_commit) if measurable else "",
             "bot_account_prs": len(bp),
             "pr_human_force_push_pct_of_bot_prs": pct(bp.human_force_push) if len(bp) else "",
             "pr_other_human_comment_pct": pct(g.other_human_comment),
             "pr_other_human_review_pct": pct(g.other_human_review),
             "pr_other_human_any_pct": pct(g.other_human_any),
             "copilot_rerun_pct": pct(g.copilot_runs >= 2) if ag == "Copilot" else "",
             "claude_trailer_commit_pct": round(100 * c[c.agent == ag].claude_trailer.mean(), 2)}
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "aidev_human_touch.csv", index=False)

    m = []
    for ag, g in pr.groupby("agent"):
        for col in ["human_commit", "human_force_push", "other_human_any"] + (["copilot_runs"] if ag == "Copilot" else []):
            if col == "human_commit" and ag in NO_AGENT_AUTHOR:
                continue
            gg = g[g.commits > 0] if col == "human_commit" else g[g.bot_pr] if col == "human_force_push" else g
            if gg.empty:
                continue
            flag = gg[col] >= 2 if col == "copilot_runs" else gg[col]
            for val, sub in gg.groupby(flag):
                m.append({"agent": ag, "touch": "copilot_rerun" if col == "copilot_runs" else col, "value": bool(val),
                          "prs": len(sub), "merged30_pct": pct(sub.merged30)})
    pd.DataFrame(m).to_csv(TAB / "aidev_human_touch_merge.csv", index=False)
    print(out.to_string(index=False))
    print(pd.DataFrame(m).to_string(index=False))


if __name__ == "__main__":
    main()
