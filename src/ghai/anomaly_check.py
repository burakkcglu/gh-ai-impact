"""Faz 1 ek ölçümleri: bot payı, push boyutu aykırıları, Create ref_type, ajan izleri, olay kaybı.

Kullanım: python -m ghai.anomaly_check data/samples/*.json.gz
Çıktı (results/tables/): pr_top_actors.csv, push_size_check.csv, create_ref_types.csv,
agent_preview.csv, event_loss.csv (event_types.csv'den)
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from .schema_check import TABLES, _write

# Önizleme için geniş ön ek listesi; sınıflandırma kararı değildir.
PREFIXES = ("codex", "copilot", "cursor", "claude", "devin")
LOGINS = ("copilot", "copilot-swe-agent[bot]", "devin-ai-integration[bot]", "google-labs-jules[bot]",
          "claude[bot]", "cursor[bot]", "chatgpt-codex-connector[bot]")
PRE, POST = ("2025-05-14-15", "2025-05-21-15"), ("2025-05-28-15", "2025-06-11-15")


def scan(path: Path) -> dict[str, Any]:
    refs: Counter[str] = Counter()
    actors: Counter[str] = Counter()
    agents: Counter[str] = Counter()
    sizes: list[int] = []
    distinct = opened = 0
    with gzip.open(path, "rb") as fh:
        for line in fh:
            ev = json.loads(line)
            p, etype = ev["payload"], ev["type"]
            if etype == "CreateEvent":
                refs[p.get("ref_type")] += 1
            elif etype == "PushEvent" and "size" in p:
                sizes.append(p["size"])
                distinct += p["distinct_size"]
            elif etype == "PullRequestEvent":
                actors[ev["actor"]["login"]] += 1
                if p["action"] == "opened":
                    opened += 1
                    ref = ((p["pull_request"].get("head") or {}).get("ref") or "")
                    head = ref.split("/")[0]
                    if "/" in ref and head in PREFIXES:
                        agents[f"branch:{head}/"] += 1
                    login = ev["actor"]["login"].lower()
                    if login in LOGINS:
                        agents[f"login:{ev['actor']['login']}"] += 1
    sizes.sort(reverse=True)
    return {"file": path.name.removesuffix(".json.gz"), "refs": refs, "actors": actors, "agents": agents,
            "opened": opened, "sizes": sizes, "distinct": distinct}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args()
    with ProcessPoolExecutor(6) as pool:
        res = sorted(pool.map(scan, args.files), key=lambda r: r["file"])
    act, push, ref, ag = [], [], [], []
    for r in res:
        n = sum(r["actors"].values())
        act += [{"file": r["file"], "rank": i + 1, "actor": a, "events": c, "pct": round(100 * c / n, 1)}
                for i, (a, c) in enumerate(r["actors"].most_common(5))]
        s = r["sizes"]
        if s:
            push.append({"file": r["file"], "pushes": len(s), "size_sum": sum(s), "distinct_sum": r["distinct"],
                         "max_size": s[0], "top20_sum": sum(s[:20]),
                         "top20_pct_of_sum": round(100 * sum(s[:20]) / sum(s), 1),
                         "size_median": s[len(s) // 2]})
        ref += [{"file": r["file"], "ref_type": k, "events": c} for k, c in r["refs"].most_common()]
        ag += [{"file": r["file"], "signal": k, "opened_prs": c, "pct_of_opened": round(100 * c / r["opened"], 2)}
               for k, c in r["agents"].most_common()]
    _write("pr_top_actors.csv", act)
    _write("push_size_check.csv", push)
    _write("create_ref_types.csv", ref)
    _write("agent_preview.csv", ag)

    cnt: dict[str, dict[str, int]] = defaultdict(dict)
    with open(TABLES / "event_types.csv") as fh:
        for row in csv.DictReader(fh):
            cnt[row["type"]][row["file"]] = int(row["events"])
    loss = []
    total: dict[str, int] = defaultdict(int)
    for c in cnt.values():
        for k, v in c.items():
            total[k] += v
    for t, c in [("ALL", total), *cnt.items()]:
        pre, post = sum(c.get(k, 0) for k in PRE) / 2, sum(c.get(k, 0) for k in POST) / 2
        if pre:
            loss.append({"type": t, "pre_mean": pre, "post_mean": post, "change_pct": round(100 * (post / pre - 1), 1)})
    _write("event_loss.csv", loss)


if __name__ == "__main__":
    main()
