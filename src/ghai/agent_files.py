"""AI ajan talimat dosyaları (AGENTS.md, CLAUDE.md, GEMINI.md, .cursorrules, .cursor/rules/, copilot-instructions.md):
bugün hangi repolarda var, ilk ne zaman eklendi?

Adımlar (ham API yanıtları data/agent_files/ altında, git dışı; her adım kaldığı yerden devam eder):
  sample     iki çerçeve: active (GH Archive 2025-09'da insanın PR açtığı repolardan rastgele) ve popular
             (Search API, en çok yıldızlı). -> data/agent_files/sample.csv
  meta       GraphQL, 20 repo/sorgu: var mı, fork/arşiv, yıldız, dil, varsayılan dal; kök yollardaki geçmiş
             (history totalCount; silinmiş dosyaları da sayar).
  trees      REST git/trees/HEAD?recursive=1: bugünkü tüm dosya yolları (alt klasörler dahil). truncated ise
             yalnız kök geçmişi kullanılır.
  dates      her repo x tür için aday yollar (bugünkü en sığ max_paths_per_type yol + geçmişi olan kök yolu);
             REST commits?path=..&per_page=1, son sayfa = en eski commit. Tarih: committer date.
  summarize  results/tables/agent_files_repos.csv (repo başına), agent_files_adoption.csv (aylık kümülatif pay)

Sınırlar: yalnız varsayılan dal; alt klasörden silinmiş dosyalar görülmez; rename takip edilmez.
Kullanım: python -m ghai.agent_files {sample,meta,resolve,meta,trees,dates,summarize}
  resolve    GraphQL'in bulamadığı repolar için REST ile yeni ad (yeniden adlandırma); meta tekrar koşulur.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import requests
import yaml

from .sampling import ROOT

CFG = yaml.safe_load((ROOT / "configs" / "agent_files.yaml").read_text())
DATA = ROOT / "data" / "agent_files"
TAB = ROOT / "results" / "tables"
TYPES = {k: re.compile(v) for k, v in CFG["types"].items()}


def session() -> requests.Session:
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                      "X-GitHub-Api-Version": "2022-11-28"})
    return s


def call(s: requests.Session, method: str, url: str, **kw) -> requests.Response:
    """Oran sınırına uyar: 403/429'da sıfırlanmayı bekler, 5xx'te yeniden dener; 404/409/422 olduğu gibi döner."""
    for attempt in range(6):
        try:
            r = s.request(method, url, timeout=120, **kw)
        except requests.RequestException:
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code in (403, 429) and ("rate limit" in r.text.lower() or r.headers.get("x-ratelimit-remaining") == "0"):
            reset = int(r.headers.get("x-ratelimit-reset", time.time() + 60))
            wait = max(5, reset - time.time() + 2)
            print(f"rate limit, {wait:.0f} s bekleniyor", flush=True)
            time.sleep(wait)
            continue
        if r.status_code >= 500:
            time.sleep(10 * (attempt + 1))
            continue
        return r
    raise RuntimeError(f"failed: {url}")


def jl_done(path: Path, key: str) -> set[str]:
    if not path.exists():
        return set()
    return {json.loads(line)[key] for line in path.open()}


def sample() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    a = CFG["frames"]["active"]
    t = ds.dataset(ROOT / "data/parquet/events", format="parquet", partitioning="hive").to_table(
        columns=["repo", "repo_id", "actor_class", "action"],
        filter=(pc.field("year") == a["year"]) & (pc.field("month") == a["month"]) & (pc.field("type") == "PullRequestEvent"))
    df = t.to_pandas()
    pool = sorted(set(df[(df.action == "opened") & (df.actor_class == "human")].repo))
    act = random.Random(a["seed"]).sample(pool, a["n"])
    p = CFG["frames"]["popular"]
    s = session()
    pop: list[str] = []
    for page in range(1, p["n"] // 100 + 1):
        r = call(s, "GET", "https://api.github.com/search/repositories",
                 params={"q": p["query"], "sort": "stars", "order": "desc", "per_page": 100, "page": page})
        r.raise_for_status()
        pop += [x["full_name"] for x in r.json()["items"]]
        time.sleep(2.1)
    with open(DATA / "sample.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "repo"])
        w.writerows([("active", x) for x in act] + [("popular", x) for x in pop[: p["n"]]])
    print(f"active pool {len(pool)}, sampled {len(act)}; popular {len(pop)}")


def repos() -> list[str]:
    return sorted({r["repo"] for r in csv.DictReader(open(DATA / "sample.csv"))})


def resolve() -> None:
    """GraphQL yeniden adlandırılmış repoları bulamıyor (NOT_FOUND); REST /repos/<ad> yönlendirmeyi izler.
    Bulunamayanlar için yeni adı data/agent_files/renames.jsonl'e yazar, meta kaydını siler (meta yeniden sorgular)."""
    out = DATA / "renames.jsonl"
    done = jl_done(out, "repo")
    rows = [json.loads(l) for l in open(DATA / "meta.jsonl")]
    nf = [r["repo"] for r in rows if r["data"] is None and r["repo"] not in done]
    s = session()
    with open(out, "a") as fh:
        for x in nf:
            r = call(s, "GET", f"https://api.github.com/repos/{x}")
            new = r.json()["full_name"] if r.ok else None
            fh.write(json.dumps({"repo": x, "status": r.status_code, "full_name": new}) + "\n")
    ren = {d["repo"]: d["full_name"] for d in map(json.loads, open(out)) if d["full_name"] and d["full_name"] != d["repo"]}
    keep = [r for r in rows if r["repo"] not in ren]
    (DATA / "meta.jsonl").write_text("".join(json.dumps(r) + "\n" for r in keep))
    print(f"NOT_FOUND {len(nf)}, yeniden adlandırılmış {len(ren)}")


def renames() -> dict[str, str]:
    p = DATA / "renames.jsonl"
    if not p.exists():
        return {}
    return {d["repo"]: d["full_name"] for d in map(json.loads, open(p)) if d["full_name"] and d["full_name"] != d["repo"]}


def meta() -> None:
    out = DATA / "meta.jsonl"
    done = jl_done(out, "repo")
    todo = [r for r in repos() if r not in done]
    alias = renames()
    s = session()
    hist = " ".join(f'h_{k}: history(path: "{p}", first: 1) {{ totalCount }}' for k, p in CFG["root_paths"].items())
    frag = ("fragment F on Repository { nameWithOwner isFork isArchived stargazerCount createdAt "
            "primaryLanguage { name } defaultBranchRef { name target { ... on Commit { oid " + hist + " } } } }")
    with open(out, "a") as fh:
        for i in range(0, len(todo), 20):  # 50'lik sorgular sunucuda zaman aşımına düşüyordu
            batch = todo[i:i + 20]
            q = " ".join(f'r{j}: repository(owner: {json.dumps(alias.get(x, x).split("/")[0])}, '
                         f'name: {json.dumps(alias.get(x, x).split("/")[1])}) {{ ...F }}' for j, x in enumerate(batch))
            try:
                r = call(s, "POST", "https://api.github.com/graphql", json={"query": "query { " + q + " } " + frag})
                body = r.json()
            except (RuntimeError, ValueError):
                # tek tek, olmazsa geçmiş alanları olmadan (çok büyük repolarda history zaman aşımına düşüyor)
                lite = frag.replace(hist, "")
                for x in batch:
                    y = alias.get(x, x).split("/")
                    one = f'r0: repository(owner: {json.dumps(y[0])}, name: {json.dumps(y[1])}) {{ ...F }}'
                    d, nf = None, False
                    for fr, tag in ((frag, False), (lite, True)):
                        try:
                            b1 = call(s, "POST", "https://api.github.com/graphql",
                                      json={"query": "query { " + one + " } " + fr}).json()
                        except (RuntimeError, ValueError):
                            continue
                        d = (b1.get("data") or {}).get("r0")
                        nf = any(e.get("type") == "NOT_FOUND" for e in b1.get("errors", []))
                        if d is not None:
                            d["history_skipped"] = tag
                        if d is not None or nf:
                            break
                    if d is not None or nf:
                        fh.write(json.dumps({"repo": x, "data": d}) + "\n")
                    print(f"meta tek {x}: {'ok' if d else 'başarısız'}", flush=True)
                continue
            data = body.get("data") or {}
            notfound = {e["path"][0] for e in body.get("errors", []) if e.get("type") == "NOT_FOUND" and e.get("path")}
            for j, x in enumerate(batch):
                # yalnız sonuç gelen ya da NOT_FOUND olan repolar yazılır; diğer hatalar sonraki koşuda yeniden denenir
                if data.get(f"r{j}") is not None or f"r{j}" in notfound:
                    fh.write(json.dumps({"repo": x, "data": data.get(f"r{j}")}) + "\n")
            fh.flush()
            print(f"meta {i + len(batch)}/{len(todo)}", flush=True)


def trees() -> None:
    out = DATA / "trees.jsonl"
    done = jl_done(out, "repo")
    todo = [r for r in repos() if r not in done]
    s = session()
    with open(out, "a") as fh:
        for n, x in enumerate(todo, 1):  # HEAD = varsayılan dal; meta adımını beklemez. 404/409: yok ya da boş repo
            try:
                r = call(s, "GET", f"https://api.github.com/repos/{x}/git/trees/HEAD", params={"recursive": 1})
            except RuntimeError:  # çok büyük repolarda sunucu tekrar tekrar 5xx veriyor: kök geçmişiyle yetinilir
                fh.write(json.dumps({"repo": x, "status": "error"}) + "\n")
                continue
            rec = {"repo": x, "status": r.status_code}
            if r.ok:
                j = r.json()
                paths = [e["path"] for e in j.get("tree", []) if e.get("type") == "blob"]
                rec |= {"truncated": j.get("truncated", False), "n_files": len(paths),
                        "hits": {k: [p for p in paths if rx.search(p)] for k, rx in TYPES.items()}}
            fh.write(json.dumps(rec) + "\n")
            if n % 100 == 0:
                fh.flush()
                print(f"trees {n}/{len(todo)} (remaining {r.headers.get('x-ratelimit-remaining')})", flush=True)


def load_trees() -> dict[str, dict]:
    """trees.jsonl; hits bugünkü TYPES kurallarıyla yeniden süzülür (dosya daha gevşek bir kuralla yazılmış olabilir)."""
    out = {}
    for line in open(DATA / "trees.jsonl"):
        r = json.loads(line)
        if r.get("hits"):
            r["hits"] = {k: [p for p in r["hits"].get(k, []) if TYPES[k].search(p)] for k in TYPES}
        out[r["repo"]] = r
    return out


def candidates() -> dict[tuple[str, str], list[str]]:
    m = {json.loads(l)["repo"]: json.loads(l)["data"] for l in open(DATA / "meta.jsonl")}
    t = load_trees()
    k_max = CFG["max_paths_per_type"]
    out: dict[tuple[str, str], list[str]] = {}
    for x, md in m.items():
        if not md or not md["defaultBranchRef"]:
            continue
        tgt = md["defaultBranchRef"]["target"]
        for k, root in CFG["root_paths"].items():
            hits = (t.get(x, {}).get("hits") or {}).get(k, [])
            if k == "cursor_rules_dir":  # klasör: dosyalar yerine klasörün kendisi
                hits = sorted({h[: h.lower().index(".cursor/rules/") + len(".cursor/rules")] for h in hits})
            paths = sorted(hits, key=lambda p: (p.count("/"), p))[:k_max]
            if tgt.get(f"h_{k}", {}).get("totalCount", 0) > 0 and root not in paths:
                paths.append(root)
            if paths:
                out[(x, k)] = paths
    return out


def dates() -> None:
    out = DATA / "dates.jsonl"
    done = {(d["repo"], d["path"]) for d in map(json.loads, out.open())} if out.exists() else set()
    todo = [(x, k, p) for (x, k), ps in candidates().items() for p in ps if (x, p) not in done]
    s = session()
    with open(out, "a") as fh:
        for n, (x, k, p) in enumerate(todo, 1):
            url = f"https://api.github.com/repos/{x}/commits"
            r = call(s, "GET", url, params={"path": p, "per_page": 1})
            rec = {"repo": x, "type": k, "path": p, "status": r.status_code, "first": None, "n_commits": 0}
            if r.ok and r.json():
                last = r.links.get("last", {}).get("url")
                n_commits = int(re.search(r"[?&]page=(\d+)", last).group(1)) if last else 1
                first = r.json()[0]
                if last:
                    r2 = call(s, "GET", last)
                    first = r2.json()[0] if r2.ok and r2.json() else first
                rec |= {"first": first["commit"]["committer"]["date"], "n_commits": n_commits}
            fh.write(json.dumps(rec) + "\n")
            if n % 50 == 0:
                fh.flush()
                print(f"dates {n}/{len(todo)} (remaining {r.headers.get('x-ratelimit-remaining')})", flush=True)


def summarize() -> None:
    samp = pd.read_csv(DATA / "sample.csv")
    m = {json.loads(l)["repo"]: json.loads(l)["data"] for l in open(DATA / "meta.jsonl")}
    t = load_trees()
    cand = {(x, p) for (x, _), ps in candidates().items() for p in ps}
    dts = pd.DataFrame([json.loads(l) for l in open(DATA / "dates.jsonl")])
    dts = dts[[(x, p) in cand for x, p in zip(dts.repo, dts.path)]]
    first = dts.dropna(subset=["first"]).groupby(["repo", "type"])["first"].min()
    rows = []
    for f, x in samp.itertuples(index=False):
        md, tr = m.get(x), t.get(x, {})
        row = {"frame": f, "repo": x, "exists": md is not None, "empty": bool(md) and md["defaultBranchRef"] is None,
               "fork": md and md["isFork"], "archived": md and md["isArchived"], "stars": md and md["stargazerCount"],
               "language": md and (md["primaryLanguage"] or {}).get("name"), "created": md and md["createdAt"][:10],
               "tree_truncated": tr.get("truncated"), "n_files": tr.get("n_files")}
        for k in CFG["types"]:
            row[f"{k}_now"] = len((tr.get("hits") or {}).get(k, []))
            row[f"{k}_first"] = first.get((x, k), pd.NA)
            if isinstance(row[f"{k}_first"], str):
                row[f"{k}_first"] = row[f"{k}_first"][:10]
        rows.append(row)
    r = pd.DataFrame(rows)
    r.to_csv(TAB / "agent_files_repos.csv", index=False)
    # aylık kümülatif pay: payda = bugün erişilebilen ve boş olmayan repolar
    base = r[r["exists"] & ~r["empty"].astype(bool)]
    months = pd.period_range("2023-01", pd.Timestamp.today().strftime("%Y-%m"), freq="M")
    out = []
    for f, g in base.groupby("frame"):
        anyf = pd.concat([pd.to_datetime(g[f"{k}_first"]) for k in CFG["types"]], axis=1).min(axis=1)
        for k in list(CFG["types"]) + ["any"]:
            col = anyf if k == "any" else pd.to_datetime(g[f"{k}_first"])
            for mo in months:
                n = int((col.dt.to_period("M") <= mo).sum())
                out.append({"frame": f, "type": k, "month": str(mo), "repos": len(g), "with_file": n,
                            "pct": round(100 * n / len(g), 3)})
    pd.DataFrame(out).to_csv(TAB / "agent_files_adoption.csv", index=False)
    s = r.groupby("frame").agg(sampled=("repo", "size"), exists=("exists", "sum"), truncated=("tree_truncated", "sum"))
    print(s.to_string())
    last = pd.DataFrame(out)
    print(last[last.month == str(months[-1])].pivot(index="type", columns="frame", values="pct").to_string())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("sample", "meta", "resolve", "trees", "dates", "summarize"))
    a = ap.parse_args()
    {"sample": sample, "meta": meta, "resolve": resolve, "trees": trees, "dates": dates, "summarize": summarize}[a.step]()


if __name__ == "__main__":
    sys.exit(main())
