"""Commit içeriği (diff) örneği: GitHub REST API'den eşleştirilmiş commit'ler.

Gruplar (seed sabit, repo başına en fazla bir commit):
  marked        : AI trailer'lı commit'ler, Claude Code GA sonrası, araç bazında üst sınırlı
  same_repo     : her işaretli commit için aynı repo ve aynı aydan bir işaretsiz commit
  random_after  : Claude Code GA sonrası rastgele işaretsiz commit'ler
  random_before : ChatGPT öncesi (2022-01 – 2022-10) rastgele işaretsiz commit'ler
Silinmiş, private olmuş ya da artık bulunamayan commit'ler status ile kaydedilir (seçilim yanlılığı).

Kullanım:
  python -m ghai.diff_sample select     # Spark -> data/diff_sample/sample.csv
  python -m ghai.diff_sample fetch      # API -> data/diff_sample/raw/<sha>.json.gz (kaldığı yerden devam)
  python -m ghai.diff_sample summarize  # -> results/tables/diff_sample_commits.csv, diff_sample_summary.csv, diff_sample_pairs.csv
Token `gh auth token` ile süreç içinde alınır; dosyaya yazılmaz.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median
from typing import Any

import requests

from . import signals
from .full_check import write
from .sampling import ROOT

DIR = ROOT / "data" / "diff_sample"
SEED = 413
TOOL_CAP = {"claude": 400, "copilot": 250, "cursor": 150, "gemini": 100}  # diğer araçlar: hepsi
N_RANDOM_AFTER, N_RANDOM_BEFORE = 1000, 500
AFTER = ("2025-06", "2025-09")
BEFORE = ("2022-01", "2022-10")
API = "https://api.github.com/repos/{repo}/commits/{sha}"


# ---------------------------------------------------------------- select
def select() -> None:
    from pyspark.sql import Window, functions as F

    from .ablation import features
    from .aggregate import month_col
    from .etl import spark_session

    spark = spark_session("local[*]", "ghai-diff-select")
    co = spark.read.parquet(str(ROOT / "data" / "parquet" / "commits")).withColumn("m", month_col())
    co = co.filter(F.col("m").between(*AFTER) | F.col("m").between(*BEFORE)).drop("m")
    ft = features(co).withColumn("m", month_col()).withColumn("r", F.rand(SEED)).cache()

    def one_per(df, *keys):
        w = Window.partitionBy(*keys).orderBy("r")
        return df.withColumn("k", F.row_number().over(w)).filter("k = 1").drop("k")

    after = ft.filter(F.col("m").between(*AFTER))
    marked = one_per(after.filter("grp = 'marked'"), "tool", "repo")
    w = Window.partitionBy("tool").orderBy("r")
    cap = F.create_map(*[x for t, n in TOOL_CAP.items() for x in (F.lit(t), F.lit(n))])
    marked = (marked.withColumn("k", F.row_number().over(w))
              .filter(F.coalesce(cap[F.col("tool")], F.lit(10**9)) >= F.col("k")).drop("k"))
    marked = marked.withColumn("group", F.lit("marked")).withColumn("pair_sha", F.col("sha"))
    pool = after.filter("grp = 'unmarked'")
    same = (pool.alias("u").join(marked.select("repo", "m", F.col("sha").alias("pair_sha")), ["repo", "m"]))
    same = one_per(same, "pair_sha").withColumn("group", F.lit("same_repo"))
    r_after = one_per(pool, "repo").orderBy("r").limit(N_RANDOM_AFTER).withColumn("group", F.lit("random_after"))
    r_before = (one_per(ft.filter(F.col("m").between(*BEFORE) & (F.col("grp") == "unmarked")), "repo")
                .orderBy("r").limit(N_RANDOM_BEFORE).withColumn("group", F.lit("random_before")))
    cols = ["group", "tool", "repo", "sha", "pair_sha", "m", "actor", "chars", "multiline", "bullet"]
    rows = []
    for df in (marked, same, r_after.withColumn("pair_sha", F.lit(None)), r_before.withColumn("pair_sha", F.lit(None))):
        rows += [r.asDict() for r in df.select(*cols).collect()]
    spark.stop()
    DIR.mkdir(parents=True, exist_ok=True)
    write(DIR, "sample.csv", rows)
    print({g: sum(r["group"] == g for r in rows) for g in ("marked", "same_repo", "random_after", "random_before")})


# ---------------------------------------------------------------- fetch
def _token() -> str:
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


KEEP = ("filename", "status", "additions", "deletions", "changes", "patch")
_lock = threading.Lock()


def _get(sess: requests.Session, url: str) -> requests.Response:
    for attempt in range(6):
        r = sess.get(url, timeout=60)
        rem = int(r.headers.get("X-RateLimit-Remaining", "1000"))
        if r.status_code in (403, 429) and (rem == 0 or "rate limit" in r.text.lower()):
            reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 60))
            wait = max(reset - time.time(), int(r.headers.get("Retry-After", "0")), 30)
            print(f"rate limit, {wait:.0f} s bekleniyor", file=sys.stderr)
            time.sleep(wait + 2)
            continue
        if r.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        if rem < 50:
            time.sleep(max(int(r.headers.get("X-RateLimit-Reset", time.time())) - time.time(), 0) + 2)
        return r
    return r


def _fetch_one(sess: requests.Session, row: dict[str, str]) -> str:
    out = DIR / "raw" / f"{row['sha']}.json.gz"
    if out.exists():
        return "cached"
    r = _get(sess, API.format(repo=row["repo"], sha=row["sha"]))
    rec: dict[str, Any] = {"sha": row["sha"], "repo": row["repo"], "http": r.status_code}
    if r.status_code == 200:
        j = r.json()
        rec |= {"stats": j.get("stats"), "parents": len(j.get("parents", [])),
                "files": [{k: f.get(k) for k in KEEP} for f in j.get("files", [])],
                "files_paged": 'rel="next"' in r.headers.get("Link", "")}
    with gzip.open(out, "wt") as fh:
        json.dump(rec, fh)
    return str(r.status_code)


def fetch(workers: int = 4) -> None:
    (DIR / "raw").mkdir(parents=True, exist_ok=True)
    with open(DIR / "sample.csv") as fh:
        rows = list(csv.DictReader(fh))
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {_token()}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "gh-archive-study"})
    done: dict[str, int] = {}
    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        for i, st in enumerate(ex.map(lambda r: _fetch_one(sess, r), rows), 1):
            done[st] = done.get(st, 0) + 1
            if i % 200 == 0:
                print(f"{i}/{len(rows)} {done} {time.time() - t0:.0f}s", flush=True)
    print(f"bitti {len(rows)} {done} {time.time() - t0:.0f}s")


# ---------------------------------------------------------------- summarize
def _rules() -> tuple[list[re.Pattern], list[tuple[str, list[re.Pattern]]], dict[str, tuple[str, ...]]]:
    cfg = signals.load("file_categories.yaml")
    agent = [re.compile(p) for p in cfg["agent_files"]]
    cats = [(c, [re.compile(p) for p in ps]) for c, ps in cfg["categories"].items()]
    com = {e: tuple(v["prefixes"]) for v in cfg["comment_prefixes"].values() for e in v["exts"]}
    return agent, cats, com


def commit_metrics(rec: dict[str, Any], rules) -> dict[str, Any]:
    agent, cats, com = rules
    add = {c: 0 for c, _ in cats} | {"other": 0}
    touched = set()
    agent_touch = agent_add = 0
    code_added = code_comment = 0
    no_patch = 0
    for f in rec["files"]:
        path = (f["filename"] or "").lower()
        cat = next((c for c, ps in cats if any(p.search(path) for p in ps)), "other")
        add[cat] += f["additions"] or 0
        touched.add(cat)
        if any(p.search(path) for p in agent):
            agent_touch = 1
            agent_add |= int(f["status"] == "added")
        ext = path.rsplit(".", 1)[-1] if "." in path else ""
        if cat == "code" and ext in com:
            if f.get("patch") is None:
                no_patch += 1
                continue
            for line in f["patch"].splitlines():
                if line.startswith("+") and not line.startswith("+++"):
                    s = line[1:].strip()
                    if s:
                        code_added += 1
                        code_comment += s.startswith(com[ext])
    st = rec.get("stats") or {}
    return {"additions": st.get("additions"), "deletions": st.get("deletions"), "n_files": len(rec["files"]),
            "files_paged": int(rec.get("files_paged", False)), "parents": rec.get("parents"),
            **{f"add_{c}": v for c, v in add.items()}, **{f"touch_{c}": int(c in touched) for c in add},
            "agent_file_touched": agent_touch, "agent_file_added": agent_add,
            "code_lines_added": code_added, "code_comment_lines": code_comment, "files_without_patch": no_patch}


def _write(name: str, rows: list[dict[str, Any]]) -> None:
    """Satırlar farklı sütunlara sahip olabilir (hatalı commit'lerde ölçü yok): birleşik başlık."""
    if not rows:
        print(f"{name}: satır yok, yazılmadı")
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    write(ROOT / "results" / "tables", name, [{k: r.get(k, "") for k in cols} for r in rows])


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Oran için %95 Wilson aralığı (yüzde)."""
    if not n:
        return (0.0, 0.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def _pct(xs: list[float]) -> float | None:
    return round(100 * mean(xs), 2) if xs else None


def summarize() -> None:
    with open(DIR / "sample.csv") as fh:
        sample = list(csv.DictReader(fh))
    rules = _rules()
    cats = [c for c, _ in rules[1]] + ["other"]
    rows = []
    for s in sample:
        p = DIR / "raw" / f"{s['sha']}.json.gz"
        rec = json.load(gzip.open(p, "rt")) if p.exists() else {"http": None}
        row = {k: s[k] for k in ("group", "tool", "repo", "sha", "pair_sha", "m")} | {"http": rec["http"]}
        if rec["http"] == 200:
            row |= commit_metrics(rec, rules)
        rows.append(row)
    _write("diff_sample_commits.csv", rows)

    groups = ["marked", "same_repo", "random_after", "random_before"] + \
        sorted({f"marked_{r['tool']}" for r in rows if r["group"] == "marked"})
    out = []
    for g in groups:
        rs = [r for r in rows if r["group"] == g or (g.startswith("marked_") and r["group"] == "marked" and f"marked_{r['tool']}" == g)]
        ok = [r for r in rs if r["http"] == 200 and r["additions"] is not None]
        if not rs:
            continue
        # Satır payları commit başına (her commit eşit ağırlık); payda listelenen dosyaların eklenen satırları.
        # Havuzlanmış pay birkaç dev commit'e bağlı kalıyordu (en büyük 5 commit toplamın %73-86'sı).
        sh = [(r, sum(r[f"add_{c}"] for c in cats)) for r in ok]
        sh = [(r, t) for r, t in sh if t > 0]
        code = [r for r in ok if r["code_lines_added"] > 0]
        out.append({
            "group": g, "n_sampled": len(rs), "n_ok": len(ok), "ok_pct": round(100 * len(ok) / len(rs), 1),
            "n_missing_404": sum(r["http"] == 404 for r in rs), "n_other_error": sum(r["http"] not in (200, 404) for r in rs),
            "median_additions": median(r["additions"] for r in ok) if ok else None,
            "median_deletions": median(r["deletions"] for r in ok) if ok else None,
            "median_files": median(r["n_files"] for r in ok) if ok else None,
            "p90_additions": sorted(r["additions"] for r in ok)[int(0.9 * (len(ok) - 1))] if ok else None,
            **{f"touch_{c}_pct": _pct([r[f"touch_{c}"] for r in ok]) for c in cats},
            "n_with_added_lines": len(sh),
            **{f"added_lines_{c}_pct": round(100 * mean(r[f"add_{c}"] / t for r, t in sh), 1) if sh else None for c in cats},
            "only_docs_pct": _pct([int(r["n_files"] > 0 and r["touch_docs"] and sum(r[f"touch_{c}"] for c in cats) == 1) for r in ok]),
            "agent_file_touched_pct": _pct([r["agent_file_touched"] for r in ok]),
            "agent_file_added_pct": _pct([r["agent_file_added"] for r in ok]),
            "n_with_code_lines": len(code),
            "comment_line_pct_mean": round(mean(100 * r["code_comment_lines"] / r["code_lines_added"] for r in code), 2) if code else None,
            "files_paged_pct": _pct([r["files_paged"] for r in ok]),
        })
    _write("diff_sample_summary.csv", out)

    by_sha = {r["sha"]: r for r in rows if r["group"] == "marked"}
    pairs = [(by_sha[r["pair_sha"]], r) for r in rows if r["group"] == "same_repo" and r["pair_sha"] in by_sha]
    pairs = [(a, u) for a, u in pairs if a["http"] == 200 and u["http"] == 200 and a["additions"] is not None and u["additions"] is not None]
    pr = []
    for tool in ["all"] + sorted({a["tool"] for a, _ in pairs}):
        ps = [(a, u) for a, u in pairs if tool == "all" or a["tool"] == tool]
        if not ps:
            continue
        pr.append({"tool": tool, "n_pairs": len(ps),
                   "marked_more_additions_pct": _pct([int(a["additions"] > u["additions"]) for a, u in ps]),
                   "ci95_low": wilson(sum(a["additions"] > u["additions"] for a, u in ps), len(ps))[0],
                   "ci95_high": wilson(sum(a["additions"] > u["additions"] for a, u in ps), len(ps))[1],
                   "tie_pct": _pct([int(a["additions"] == u["additions"]) for a, u in ps]),
                   "median_additions_marked": median(a["additions"] for a, _ in ps),
                   "median_additions_unmarked": median(u["additions"] for _, u in ps),
                   "marked_more_files_pct": _pct([int(a["n_files"] > u["n_files"]) for a, u in ps]),
                   "marked_touch_test_pct": _pct([a["touch_test"] for a, _ in ps]),
                   "unmarked_touch_test_pct": _pct([u["touch_test"] for _, u in ps])})
    _write("diff_sample_pairs.csv", pr)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("select", "fetch", "summarize"))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    {"select": select, "fetch": lambda: fetch(a.workers), "summarize": summarize}[a.step]()


if __name__ == "__main__":
    main()
