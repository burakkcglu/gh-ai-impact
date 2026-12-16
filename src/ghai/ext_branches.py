"""GH Archive uzatma örneklemi (data/raw_ext): ajan dal öneklerinin payı. PushEvent ref ve PR opened head.ref.
Ekim 2025 kırpmasından sonra da iki alan duruyor. Kullanım: python -m ghai.ext_branches data/raw_ext results/tables/ext_branch_counts.csv
Not: Kasım–Aralık 2026 dosyalarında PushEvent yok; 2026 PR olaylarının çoğu eksik (ext_coverage.csv)."""
import gzip, json, sys, collections, pathlib, re
PRE=("copilot/","codex/","claude/","cursor/","devin/")
rows=[]
for f in sorted(pathlib.Path(sys.argv[1]).rglob("*.json.gz")):
    c=collections.Counter()
    with gzip.open(f,"rt",errors="replace") as fh:
        for line in fh:
            if '"PushEvent"' not in line and '"PullRequestEvent"' not in line: continue
            e=json.loads(line); t=e["type"]; p=e.get("payload") or {}
            if t=="PushEvent":
                ref=(p.get("ref") or "").removeprefix("refs/heads/"); c["push"]+=1
                for x in PRE:
                    if ref.startswith(x): c["push_"+x[:-1]]+=1
            elif t=="PullRequestEvent" and p.get("action")=="opened":
                pr=p.get("pull_request") or {}; ref=((pr.get("head") or {}).get("ref")) or ""; c["pr_opened"]+=1
                if ref=="" : c["pr_noref"]+=1
                for x in PRE:
                    if ref.startswith(x):
                        c["pr_"+x[:-1]]+=1
                        if (e["actor"]["login"]).lower()=="copilot" and x=="copilot/": c["pr_copilot_by_app"]+=1
    rows.append({"file":f.name[:-8],**c}); print(f.name, dict(c), flush=True, file=sys.stderr)
import pandas as pd
pd.DataFrame(rows).fillna(0).to_csv(sys.argv[2],index=False)
