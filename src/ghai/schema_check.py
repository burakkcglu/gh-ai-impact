"""Örnek saatlik dosyalarda boyut, olay sayısı ve alan doluluk oranlarını ölçer.

Kullanım: python -m ghai.schema_check data/samples/*.json.gz
Çıktı (results/tables/): data_sizes.csv, field_availability.csv, event_types.csv,
pr_actions.csv, minute_coverage.csv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "tables"


def _get(obj: Any, *path: str) -> Any:
    for key in path:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


def _has_message(p: dict) -> bool:
    commits = p.get("commits")
    return bool(commits) and any(isinstance(c, dict) and c.get("message") is not None for c in commits)


# alan adı -> (olay tipi, alan dolu mu?). "commits (key)" anahtarın varlığını ölçer:
# boş dizi (ör. dal silme/oluşturma push'u) eksik alan sayılmaz.
FIELDS: dict[str, tuple[str, Callable[[dict], bool]]] = {
    "push.commits (key)": ("PushEvent", lambda p: isinstance(p.get("commits"), list)),
    "push.commits[].message": ("PushEvent", _has_message),
    "push.size": ("PushEvent", lambda p: p.get("size") is not None),
    "push.distinct_size": ("PushEvent", lambda p: p.get("distinct_size") is not None),
    "push.ref": ("PushEvent", lambda p: p.get("ref") is not None),
    "pr.merged": ("PullRequestEvent", lambda p: _get(p, "pull_request", "merged") is not None),
    "pr.additions": ("PullRequestEvent", lambda p: _get(p, "pull_request", "additions") is not None),
    "pr.deletions": ("PullRequestEvent", lambda p: _get(p, "pull_request", "deletions") is not None),
    "pr.created_at": ("PullRequestEvent", lambda p: _get(p, "pull_request", "created_at") is not None),
    "pr.closed_at": ("PullRequestEvent", lambda p: _get(p, "pull_request", "closed_at") is not None),
    "pr.title": ("PullRequestEvent", lambda p: _get(p, "pull_request", "title") is not None),
    "pr.user.login": ("PullRequestEvent", lambda p: _get(p, "pull_request", "user", "login") is not None),
    "pr.head.ref": ("PullRequestEvent", lambda p: _get(p, "pull_request", "head", "ref") is not None),
    "pr.base.repo.language": (
        "PullRequestEvent",
        lambda p: _get(p, "pull_request", "base", "repo", "language") is not None,
    ),
    "create.ref_type": ("CreateEvent", lambda p: p.get("ref_type") is not None),
}


def scan(path: Path) -> dict[str, Any]:
    """Bir dosyayı baştan sona okur ve sayaçları döndürür."""
    types: Counter[str] = Counter()
    actions: Counter[str] = Counter()
    minutes: Counter[str] = Counter()
    filled: Counter[str] = Counter()
    closed_merged: Counter[str] = Counter()
    raw_bytes = bad = new_repos = 0
    size_sum = commits_listed = over20 = 0
    with gzip.open(path, "rb") as fh:
        for line in fh:
            raw_bytes += len(line)
            try:
                ev = json.loads(line)
            except ValueError:
                bad += 1
                continue
            etype, payload = ev["type"], ev.get("payload") or {}
            types[etype] += 1
            minutes[ev["created_at"][:16]] += 1
            for name, (ftype, test) in FIELDS.items():
                if etype == ftype and test(payload):
                    filled[name] += 1
            if etype == "PullRequestEvent":
                action = payload.get("action") or "(none)"
                actions[action] += 1
                if action == "closed":
                    closed_merged[str(_get(payload, "pull_request", "merged"))] += 1
            elif etype == "PushEvent":
                size_sum += payload.get("size") or 0
                commits_listed += len(payload.get("commits") or [])
                over20 += (payload.get("size") or 0) > 20
            elif etype == "CreateEvent":
                new_repos += payload.get("ref_type") == "repository"
    return {
        "file": path.name.removesuffix(".json.gz"), "gz": path.stat().st_size, "raw": raw_bytes,
        "bad": bad, "types": types, "actions": actions, "minutes": minutes, "filled": filled,
        "closed_merged": closed_merged, "new_repos": new_repos, "size_sum": size_sum,
        "commits_listed": commits_listed, "over20": over20,
    }


def _write(name: str, rows: list[dict[str, Any]]) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    with open(TABLES / name, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        res = sorted(pool.map(scan, args.files), key=lambda r: r["file"])

    sizes, fields, etypes, acts, mins = [], [], [], [], []
    for r in res:
        n = sum(r["types"].values())
        sizes.append({
            "file": r["file"], "gz_mb": round(r["gz"] / 1e6, 1), "raw_mb": round(r["raw"] / 1e6, 1),
            "ratio": round(r["raw"] / r["gz"], 2), "events": n, "bad_lines": r["bad"],
            "push": r["types"]["PushEvent"], "pull_request": r["types"]["PullRequestEvent"],
            "create": r["types"]["CreateEvent"], "issues": r["types"]["IssuesEvent"],
            "new_repos": r["new_repos"], "push_size_sum": r["size_sum"],
            "commits_listed": r["commits_listed"], "pushes_over_20": r["over20"],
        })
        for name, (ftype, _) in FIELDS.items():
            base = r["types"][ftype]
            fields.append({
                "file": r["file"], "field": name, "events": base, "filled": r["filled"][name],
                "fill_pct": round(100 * r["filled"][name] / base, 2) if base else "",
            })
        etypes += [{"file": r["file"], "type": t, "events": c, "pct": round(100 * c / n, 2)}
                   for t, c in r["types"].most_common()]
        acts += [{"file": r["file"], "action": a, "events": c,
                  "closed_merged_true": r["closed_merged"]["True"] if a == "closed" else "",
                  "closed_merged_missing": r["closed_merged"]["None"] if a == "closed" else ""}
                 for a, c in r["actions"].most_common()]
        hour = {m: c for m, c in r["minutes"].items()}
        vals = list(hour.values())
        mins.append({"file": r["file"], "minutes_with_events": len(vals), "min_per_minute": min(vals),
                     "median_per_minute": sorted(vals)[len(vals) // 2], "max_per_minute": max(vals)})
    _write("data_sizes.csv", sizes)
    _write("field_availability.csv", fields)
    _write("event_types.csv", etypes)
    _write("pr_actions.csv", acts)
    _write("minute_coverage.csv", mins)


if __name__ == "__main__":
    main()
