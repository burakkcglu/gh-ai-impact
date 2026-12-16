"""GitHub Search API: rastgele kısa zaman pencerelerinden PR örneği (2026 PR artışının kaynağı kim?).

Her örnek ay için rastgele başlangıç anları seçilir (sabit tohum). Pencere uzunluğu, aylık toplamdan (Search API,
`search_monthly_totals.csv` ya da `search_pr_composition.csv`) beklenen ~60 PR'a göre ayarlanır. Penceredeki PR'lar
`sort=created` ile en fazla 100 tane alınır. Ardından örnekteki repoların ve PR açan hesapların bir alt örneği için
REST API'den oluşturulma tarihi çekilir (core limit, Search değil).

Ham kayıtlar yalnız data/search_pr_sample/ altına yazılır (gitignore; login ve repo adları commit'lenmez).
Özet: results/tables/search_pr_sample.csv (month, metric, value, n).

Kullanım: python -m ghai.search_pr_sample [--months 2024-09,2025-03,...] [--windows 40] [--lookups 250]
"""
from __future__ import annotations

import argparse
import calendar
import csv
import json
import random
import re
import statistics
import subprocess
import time
from datetime import datetime, timedelta, timezone

import requests

from .sampling import ROOT
from .search_probe import get

RAW = ROOT / "data" / "search_pr_sample"
OUT = ROOT / "results" / "tables" / "search_pr_sample.csv"
TOTALS = ROOT / "results" / "tables" / "search_monthly_totals.csv"
MONTHS = ["2024-09", "2025-03", "2025-09", "2026-03", "2026-07", "2026-11"]
TARGET = 60

CONV = re.compile(r"^(feat|fix|chore|docs|refactor|test|style|perf|ci|build)(\([^)]*\))?!?:", re.I)
BODY = {
    "claude_code": re.compile(r"generated with \[?claude code|claude\.ai/code|claude\.com/claude-code", re.I),
    "codex": re.compile(r"chatgpt\.com/codex", re.I),
    "copilot": re.compile(r"\bcopilot\b", re.I),
    "cursor": re.compile(r"cursor\.com|\bcursor agent\b", re.I),
    "devin": re.compile(r"app\.devin\.ai", re.I),
}


def iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def month_total(mon: str) -> int:
    with open(TOTALS) as fh:
        for r in csv.DictReader(fh):
            if r["month"] == mon:
                return int(r["prs"])
    raise KeyError(mon)


def fetch_windows(sess: requests.Session, mon: str, n: int, rng: random.Random) -> list[dict]:
    y, m = map(int, mon.split("-"))
    days = calendar.monthrange(y, m)[1]
    secs = days * 86400
    length = max(1, round(TARGET / (month_total(mon) / secs)))
    start0 = datetime(y, m, 1, tzinfo=timezone.utc)
    out = []
    for i in range(n):
        t0 = start0 + timedelta(seconds=rng.randrange(secs - length))
        t1 = t0 + timedelta(seconds=length - 1)
        q = f"is:pr created:{iso(t0)}..{iso(t1)}"
        d = get_page(sess, q)
        for it in d["items"]:
            out.append({
                "window": i, "window_total": d["total_count"], "window_len_s": length,
                "repo": it["repository_url"].split("/repos/")[1], "login": it["user"]["login"],
                "user_type": it["user"]["type"], "assoc": it.get("author_association"),
                "created_at": it["created_at"], "closed_at": it["closed_at"],
                "merged_at": (it.get("pull_request") or {}).get("merged_at"), "comments": it["comments"],
                "draft": it.get("draft"), "title": it["title"],
                "body_flags": [k for k, p in BODY.items() if p.search(it.get("body") or "")],
            })
        print(mon, i, d["total_count"], len(d["items"]), flush=True)
    return out


def get_page(sess: requests.Session, q: str) -> dict:
    for attempt in range(6):
        r = sess.get("https://api.github.com/search/issues",
                     params={"q": q, "per_page": 100, "sort": "created", "order": "asc"}, timeout=120)
        if r.status_code in (403, 429):
            reset = int(r.headers.get("x-ratelimit-reset", time.time() + 60))
            time.sleep(max(5, reset - time.time() + 2)); continue
        if r.status_code >= 500:
            time.sleep(10 * (attempt + 1)); continue
        r.raise_for_status(); time.sleep(2.1)
        return r.json()
    raise RuntimeError(q)


def lookup(sess: requests.Session, path: str) -> dict | None:
    for attempt in range(4):
        r = sess.get(f"https://api.github.com/{path}", timeout=60)
        if r.status_code in (404, 451, 410):
            return None
        if r.status_code in (403, 429) and r.headers.get("x-ratelimit-remaining") == "0":
            reset = int(r.headers.get("x-ratelimit-reset", time.time() + 60))
            time.sleep(max(5, reset - time.time() + 2)); continue
        if r.status_code >= 500 or r.status_code == 403:
            time.sleep(5 * (attempt + 1)); continue
        r.raise_for_status(); time.sleep(0.25)
        return r.json()
    return None


def summarize(mon: str, rows: list[dict], repos: dict, users: dict) -> list[dict]:
    n = len(rows)
    out: list[dict] = []

    def add(metric: str, num: float, den: int) -> None:
        out.append({"month": mon, "metric": metric, "value": round(100 * num / den, 2) if den else "", "n": den})

    out.append({"month": mon, "metric": "prs_sampled", "value": n, "n": n})
    out.append({"month": mon, "metric": "windows_truncated", "value": len({r["window"] for r in rows if r["window_total"] > 100}), "n": ""})
    add("pct_bot_account", sum(r["user_type"] == "Bot" for r in rows), n)
    for a in ["OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "NONE"]:
        add(f"pct_assoc_{a.lower()}", sum(r["assoc"] == a for r in rows), n)
    add("pct_author_is_repo_owner", sum(r["repo"].split("/")[0].lower() == r["login"].lower() for r in rows), n)
    add("pct_merged", sum(bool(r["merged_at"]) for r in rows), n)
    for lab, sec in [("1min", 60), ("10min", 600), ("1h", 3600), ("1d", 86400)]:
        add(f"pct_merged_within_{lab}", sum(bool(r["merged_at"]) and
                                            (parse(r["merged_at"]) - parse(r["created_at"])).total_seconds() <= sec
                                            for r in rows), n)
    add("pct_no_comments", sum(r["comments"] == 0 for r in rows), n)
    add("pct_draft", sum(bool(r["draft"]) for r in rows), n)
    add("pct_conventional_title", sum(bool(CONV.match(r["title"] or "")) for r in rows), n)
    for k in BODY:
        add(f"pct_body_{k}", sum(k in r["body_flags"] for r in rows), n)
    add("pct_body_any_ai", sum(bool(set(r["body_flags"]) - {"copilot"}) for r in rows), n)
    add("distinct_repos_per_100_prs", len({r["repo"] for r in rows}), n)
    add("distinct_authors_per_100_prs", len({r["login"] for r in rows}), n)

    # Repo ve hesap yaşı: PR anındaki yaş, alt örnekteki PR'lar üzerinden
    def ages(key: str, table: dict, field: str) -> list[float]:
        v = []
        for r in rows:
            meta = table.get(r[key])
            if meta and meta.get(field):
                v.append((parse(r["created_at"]) - parse(meta[field])).total_seconds() / 86400)
        return v

    for name, key, table in [("repo", "repo", repos), ("author", "login", users)]:
        looked = [r for r in rows if r[key] in table]
        missing = sum(table[r[key]] is None for r in looked)
        add(f"pct_{name}_lookup_missing", missing, len(looked))
        v = ages(key, table, "created_at")
        if v:
            out.append({"month": mon, "metric": f"median_{name}_age_days", "value": round(statistics.median(v), 1), "n": len(v)})
            for d in (1, 7, 30, 365):
                add(f"pct_{name}_age_le_{d}d", sum(x <= d for x in v), len(v))
    fk = [repos[r["repo"]]["fork"] for r in rows if repos.get(r["repo"])]
    add("pct_repo_is_fork", sum(fk), len(fk))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", default=",".join(MONTHS))
    ap.add_argument("--windows", type=int, default=40)
    ap.add_argument("--lookups", type=int, default=250, help="ay başına bakılacak en fazla repo ve hesap sayısı")
    ap.add_argument("--seed", type=int, default=411)
    a = ap.parse_args()
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    RAW.mkdir(parents=True, exist_ok=True)
    summary: list[dict] = []
    for mon in a.months.split(","):
        rng = random.Random(f"{a.seed}-{mon}")
        f_raw = RAW / f"{mon}.jsonl"
        if f_raw.exists():
            rows = [json.loads(l) for l in f_raw.read_text().splitlines()]
        else:
            rows = fetch_windows(sess, mon, a.windows, rng)
            f_raw.write_text("".join(json.dumps(r) + "\n" for r in rows))
        f_meta = RAW / f"{mon}_meta.json"
        if f_meta.exists():
            meta = json.loads(f_meta.read_text())
        else:
            repos_l = sorted({r["repo"] for r in rows}); users_l = sorted({r["login"] for r in rows})
            rng.shuffle(repos_l); rng.shuffle(users_l)
            meta = {"repos": {}, "users": {}}
            for rp in repos_l[:a.lookups]:
                j = lookup(sess, f"repos/{rp}")
                meta["repos"][rp] = {"created_at": j["created_at"], "fork": j["fork"]} if j else None
            for u in users_l[:a.lookups]:
                j = lookup(sess, f"users/{u}")
                meta["users"][u] = {"created_at": j["created_at"], "type": j["type"]} if j else None
            f_meta.write_text(json.dumps(meta))
            print(mon, "lookups done", flush=True)
        summary += summarize(mon, rows, meta["repos"], meta["users"])
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "metric", "value", "n"])
        w.writeheader(); w.writerows(summary)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
