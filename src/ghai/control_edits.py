"""Kontrol repolarında değişikliklerin boyutu (edit analizi): commit başına satır ve dosya sayısı.

Yerel klonlar ağaçsız (tree:0) olduğu için satır sayıları GitHub GraphQL'den alınır; büyük indirme gerekmez. Örnek:
repo × ay başına rastgele N commit (merge hariç), ayrıca AI izli commit'lerden repo başına en çok M tane.
Tarih: author date (control_repos ile aynı).

Kullanım: python -m ghai.control_edits sample | fetch [--limit K] | summarize
Çıktı: data/control_edits/{sample.csv,stats.jsonl} (git dışı); results/tables/control_edits_halfyear.csv, control_edits_ai.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import requests

from .sampling import ROOT

D, T = ROOT / "data" / "control_edits", ROOT / "results" / "tables"
GITHUB = {"gentoo": "gentoo/gentoo", "netbsd-src": "NetBSD/src", "qemu": "qemu/qemu", "wine": "wine-mirror/wine",
          "linux": "torvalds/linux", "llvm-project": "llvm/llvm-project", "nixpkgs": "NixOS/nixpkgs",
          "freebsd-src": "freebsd/freebsd-src"}
N, M, SEED, BATCH, LAST = 60, 600, 2026, 40, "2026-11"


def sample() -> None:
    D.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    marked: dict[str, dict[str, str]] = defaultdict(dict)
    with open(T / "control_ai_commits.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            marked[r["repo"]][r["sha"]] = r["author_date"][:7]
    rows = []
    for repo in GITHUB:
        log = subprocess.run(["git", "-C", str(ROOT / "repos_control" / f"{repo}.git"), "log", "--no-merges",
                              "--since=2021-01-01", "--format=%H %aI"], capture_output=True, text=True, check=True).stdout
        by: dict[str, list[str]] = defaultdict(list)
        for line in log.splitlines():
            sha, dt = line.split(" ", 1)
            if "2021-01" <= dt[:7] <= LAST:
                by[dt[:7]].append(sha)
        for m, shas in sorted(by.items()):
            rows += [(repo, m, s, int(s in marked[repo]), "random") for s in rng.sample(sorted(shas), min(N, len(shas)))]
        ai = sorted((s, m) for s, m in marked[repo].items() if m <= LAST)
        rows += [(repo, m, s, 1, "ai") for s, m in rng.sample(ai, min(M, len(ai)))]
    with open(D / "sample.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "month", "sha", "ai", "source"])
        w.writerows(rows)
    print(len(rows), "satır")


def fetch(limit: int | None) -> None:
    with open(D / "sample.csv", newline="") as fh:
        want: dict[str, list[str]] = defaultdict(list)
        for r in csv.DictReader(fh):
            want[r["repo"]].append(r["sha"])
    out = D / "stats.jsonl"
    done = {json.loads(x)["sha"] for x in open(out)} if out.exists() else set()
    jobs = []
    for repo, shas in want.items():
        todo = [s for s in dict.fromkeys(shas) if s not in done]
        jobs += [(repo, todo[i:i + BATCH]) for i in range(0, len(todo), BATCH)]
    jobs = jobs[:limit]
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    head = {"Authorization": f"Bearer {token}"}

    def call(repo: str, shas: list[str]) -> list[dict]:
        own, name = GITHUB[repo].split("/")
        body = " ".join(f'c{i}: object(oid:"{s}"){{... on Commit{{additions deletions changedFilesIfAvailable}}}}' for i, s in enumerate(shas))
        for k in range(6):
            try:
                r = requests.post("https://api.github.com/graphql", headers=head, timeout=90,
                                  json={"query": f'{{repository(owner:"{own}",name:"{name}"){{{body}}} rateLimit{{remaining resetAt}}}}'})
                j = r.json() if r.status_code == 200 else {}
            except (requests.RequestException, ValueError):
                r, j = None, {}
            got = (j.get("data") or {}).get("repository")
            if got:
                return [{"repo": repo, "sha": s, **({"missing": True} if not got.get(f"c{i}") else
                         {"add": got[f"c{i}"]["additions"], "del": got[f"c{i}"]["deletions"], "files": got[f"c{i}"]["changedFilesIfAvailable"]})}
                        for i, s in enumerate(shas)]
            wait = int(r.headers.get("retry-after", 0)) if r is not None else 0
            if r is not None and r.headers.get("x-ratelimit-remaining") == "0":
                wait = max(wait, int(r.headers["x-ratelimit-reset"]) - int(time.time()) + 2)
            if not wait and k >= 1 and len(shas) > 5:  # ağır diff'ler zaman aşımına düşüyor: böl
                h = len(shas) // 2
                return call(repo, shas[:h]) + call(repo, shas[h:])
            time.sleep(max(wait, 5 * (k + 1)))
        return []  # yazılmaz; yeniden koşulunca denenir

    t0, n = time.time(), 0
    with open(out, "a") as fh, ThreadPoolExecutor(3) as pool:
        for k, res in enumerate(pool.map(lambda j: call(*j), jobs), 1):
            for x in res:
                fh.write(json.dumps(x) + "\n")
            fh.flush()
            n += len(res)
            if k % 50 == 0 or k == len(jobs):
                print(f"{k}/{len(jobs)} istek, {n} commit, {time.time() - t0:.0f} s", flush=True)


def summarize() -> None:
    import numpy as np
    import pandas as pd
    s = pd.read_csv(D / "sample.csv")
    st = pd.read_json(D / "stats.jsonl", lines=True).drop_duplicates("sha")
    d = s.merge(st[["sha", "add", "del", "files"]], on="sha", how="left")
    print("eksik:", d["add"].isna().groupby(d.repo).sum().to_dict())
    d = d.dropna(subset=["add"])
    d["lines"] = d["add"] + d["del"]
    d["half"] = d.month.str[:4] + "H" + np.where(d.month.str[5:].astype(int) <= 6, "1", "2")
    rng = np.random.default_rng(SEED)

    def med_ci(x: np.ndarray) -> tuple[float, float]:
        bs = np.median(rng.choice(x, (1000, len(x))), axis=1)
        return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

    def row(g: pd.DataFrame) -> dict:
        lo, hi = med_ci(g.lines.to_numpy())
        return {"n": len(g), "median_lines": g.lines.median(), "ci95_low": lo, "ci95_high": hi,
                "median_additions": g["add"].median(), "median_deletions": g["del"].median(),
                "p90_lines": g.lines.quantile(.9), "median_files": g.files.median(),
                "ge_100_lines_pct": round(100 * (g.lines >= 100).mean(), 1)}
    r = d[d.source == "random"]
    h = pd.DataFrame([{"repo": a, "half": b, **row(g)} for (a, b), g in r.groupby(["repo", "half"])])
    h.to_csv(T / "control_edits_halfyear.csv", index=False)
    out = []
    for repo, g in d.groupby("repo"):
        ai = g[g.ai == 1].drop_duplicates("sha")
        if len(ai) < 50:
            continue
        # işaretsizler: işaretlilerin ay dağılımına göre ağırlıklandırmak yerine aynı aylardan, işaretli sayısıyla orantılı çekilir
        un = r[(r.repo == repo) & (r.ai == 0)]
        w = ai.month.value_counts(normalize=True)
        un = un[un.month.isin(w.index)]
        p = un.month.map(w / un.month.value_counts())
        pick = un.sample(2000, replace=True, weights=p, random_state=SEED)
        u = row(un) | {"median_lines": pick.lines.median(), "median_additions": pick["add"].median(),
                       "median_deletions": pick["del"].median(), "p90_lines": pick.lines.quantile(.9),
                       "median_files": pick.files.median(), "ge_100_lines_pct": round(100 * (pick.lines >= 100).mean(), 1),
                       "ci95_low": "", "ci95_high": ""}
        out += [{"repo": repo, "group": "ai_marked", **row(ai)}, {"repo": repo, "group": "unmarked_same_months", **u}]
    pd.DataFrame(out).to_csv(T / "control_edits_ai.csv", index=False)
    print(h.pivot(index="repo", columns="half", values="median_lines").to_string())
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("sample", "fetch", "summarize"))
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    fetch(a.limit) if a.step == "fetch" else {"sample": sample, "summarize": summarize}[a.step]()
