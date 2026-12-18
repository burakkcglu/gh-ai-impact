"""Kontrol repolarında PR / merge request analizi.

wine    gitlab.winehq.org REST API: 2021'den beri açılan tüm merge request'ler (açılış, merge, kapanış zamanı).
github  Gentoo, FreeBSD, LLVM, nixpkgs: Search API ile çeyrek başına açılan / merge edilen PR sayısı ve gövdede AI imzası;
        ayrıca çeyrek başına rastgele 3 günün PR'larından (gün başına en çok 100) boyut ve süre (GraphQL).
Dikkat: Gentoo ve FreeBSD'de PR'lar çoğu zaman elle push'lanıp kapatılıyor; GitHub'ın "merged" durumu kabul oranını göstermez.
Linux, QEMU ve NetBSD'de katkı yolu GitHub PR'ı değil; dahil edilmedi.

Kullanım: python -m ghai.control_prs wine | github | summarize
Çıktı: data/control_prs/ (git dışı); results/tables/control_prs_quarterly.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import subprocess
import time
from datetime import date, timedelta

import requests

from .sampling import ROOT

D, T = ROOT / "data" / "control_prs", ROOT / "results" / "tables"
REPOS = {"gentoo": "gentoo/gentoo", "freebsd-src": "freebsd/freebsd-src", "llvm-project": "llvm/llvm-project", "nixpkgs": "NixOS/nixpkgs"}
SIGN = '"Generated with Claude Code" in:body'
END = date(2026, 12, 1)
# Wine: başlık/açıklamada AI aracı geçmesi. Kullanım beyanı, hata bulma ya da reddedilme bağlamı olabilir; elle okunmalı.
AI_WORD = re.compile(r"\b(claude(?: code)?|chatgpt|copilot|codex|gemini|llms?|ai[- ]generated)\b", re.I)


def quarters() -> list[tuple[str, date, date]]:
    out = []
    for y in range(2021, 2027):
        for q in range(4):
            a = date(y, 3 * q + 1, 1)
            z = date(y + (q == 3), (3 * q + 3) % 12 + 1, 1)
            out.append((f"{y}Q{q + 1}", a, min(z, END) - timedelta(days=1)))
    return out


def wine() -> None:
    D.mkdir(parents=True, exist_ok=True)
    s, page, rows = requests.Session(), "1", []
    while page:
        for k in range(5):
            r = s.get("https://gitlab.winehq.org/api/v4/projects/wine%2Fwine/merge_requests", timeout=60,
                      params={"state": "all", "scope": "all", "created_after": "2021-01-01", "order_by": "created_at", "sort": "asc",
                              "per_page": 100, "page": page})
            if r.status_code == 200:
                break
            time.sleep(10 * (k + 1))
        r.raise_for_status()
        rows += [{k: x[k] for k in ("iid", "state", "created_at", "merged_at", "closed_at", "draft")}
                 | {"ai_sign": bool(AI_WORD.search(f"{x['title']} {x['description'] or ''}"))} for x in r.json()]
        page = r.headers.get("x-next-page")
        time.sleep(0.5)
    with open(D / "wine.json", "w") as fh:
        json.dump(rows, fh)
    print("wine MR:", len(rows), rows[0]["created_at"][:10], rows[-1]["created_at"][:10])


def github() -> None:
    from .search_probe import get
    D.mkdir(parents=True, exist_ok=True)
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    rng = random.Random(2026)
    cf, pf = D / "counts.csv", D / "prs.jsonl"
    done = {(r["repo"], r["quarter"]) for r in csv.DictReader(open(cf))} if cf.exists() else set()
    with open(cf, "a", newline="") as fc, open(pf, "a") as fp:
        w = csv.writer(fc)
        if not done:
            w.writerow(["repo", "quarter", "opened", "merged", "ai_sign"])
        for repo, full in REPOS.items():
            for q, a, z in quarters():
                days = rng.sample(range((z - a).days + 1), 3)
                if (repo, q) in done:
                    continue
                base = f"repo:{full} is:pr created:{a}..{z}"
                n = [get(sess, "issues", x)["total_count"] for x in (base, base + " is:merged", f"{base} {SIGN}")]
                for k in days:
                    day = a + timedelta(days=k)
                    gq = ('query($q:String!){search(query:$q,type:ISSUE,first:100){nodes{... on PullRequest{number createdAt mergedAt '
                          'closedAt additions deletions changedFiles author{login __typename}}}}}')
                    for t in range(5):
                        try:
                            r = sess.post("https://api.github.com/graphql", timeout=90,
                                          json={"query": gq, "variables": {"q": f"repo:{full} is:pr created:{day}"}})
                        except requests.RequestException:  # bağlantı koptu: bekle, yeniden dene
                            time.sleep(15 * (t + 1))
                            continue
                        j = r.json() if r.status_code == 200 else {}
                        if j.get("data"):
                            break
                        time.sleep(max(15 * (t + 1), int(r.headers.get("retry-after", 0))))
                    else:
                        raise RuntimeError(f"graphql: {repo} {day}")
                    for x in j["data"]["search"]["nodes"]:
                        if x:
                            au = x.pop("author") or {}
                            fp.write(json.dumps({"repo": repo, "quarter": q, **x, "bot": au.get("__typename") == "Bot"}) + "\n")
                    time.sleep(1)
                w.writerow([repo, q, *n])
                fc.flush(), fp.flush()
            print(repo, "ok", flush=True)


def summarize() -> None:
    import pandas as pd
    w = pd.read_json(D / "wine.json")
    for c in ("created_at", "merged_at", "closed_at"):
        w[c] = pd.to_datetime(w[c], utc=True)
    w = w[w.created_at < pd.Timestamp(END, tz="UTC")]
    w["quarter"] = w.created_at.dt.year.astype(str) + "Q" + w.created_at.dt.quarter.astype(str)
    w["h"] = (w.merged_at - w.created_at).dt.total_seconds() / 3600
    rows = [{"repo": "wine", "quarter": q, "opened": len(g), "merged_pct": round(100 * (g.state == "merged").mean(), 1),
             "ai_sign": int(g.ai_sign.sum()), "sample_n": len(g), "median_hours_to_merge": round(g.h.median(), 1)} for q, g in w.groupby("quarter")]
    if (D / "counts.csv").exists():
        c = pd.read_csv(D / "counts.csv")
        p = pd.read_json(D / "prs.jsonl", lines=True).drop_duplicates(["repo", "number"])
        p = p[~p.bot]
        p["lines"] = p.additions + p.deletions
        for k in ("createdAt", "mergedAt", "closedAt"):
            p[k] = pd.to_datetime(p[k], utc=True)
        for r in c.itertuples():
            g = p[(p.repo == r.repo) & (p.quarter == r.quarter)]
            rows.append({"repo": r.repo, "quarter": r.quarter, "opened": r.opened, "merged_pct": round(100 * r.merged / r.opened, 1) if r.opened else "",
                         "ai_sign": r.ai_sign, "ai_sign_pct": round(100 * r.ai_sign / r.opened, 3) if r.opened else "", "sample_n": len(g),
                         "median_lines": g.lines.median(), "median_files": g.changedFiles.median(),
                         "median_hours_to_close": round((g.closedAt - g.createdAt).dt.total_seconds().median() / 3600, 1)})
    d = pd.DataFrame(rows)
    d.to_csv(T / "control_prs_quarterly.csv", index=False)
    print(d.to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("wine", "github", "summarize"))
    {"wine": wine, "github": github, "summarize": summarize}[ap.parse_args().step]()
