"""GitHub Search API: aylık ajan PR sayısı, payı ve merge oranı (Ocak 2025 – Kasım 2026).

PR araması kararlı (search_api_probe.csv: incomplete=false, tekrar farkı ~%0); commit araması kullanılmaz.
Ajan hesapları configs/search_agents.yaml'dan okunur. Codex ölçülemez: PR'ı kullanıcı hesabı açar, `codex/`
dal öneki aramada önek olarak sorgulanamaz.
merged = o ay AÇILIP bugüne kadar merge edilmiş PR'lar: son aylar sağdan sansürlü (merge için daha az süre geçti).

Kullanım: python -m ghai.search_prs [--start 2025-01] [--end 2026-11]   (toplama)
          python -m ghai.search_prs --summarize                          (pay ve merge oranı)
Çıktı: results/tables/search_agent_prs.csv, results/tables/search_agent_share.csv
"""
from __future__ import annotations

import argparse
import csv
import subprocess
from datetime import datetime, timezone

import requests
import yaml

from .sampling import ROOT
from .search_probe import get, months

OUT = ROOT / "results" / "tables" / "search_agent_prs.csv"
CFG = ROOT / "configs" / "search_agents.yaml"


def summarize() -> None:
    """Aylık ajan payı (% tüm açılan PR) ve merge oranı (% o ay açılıp merge edilen)."""
    import pandas as pd
    d = pd.read_csv(OUT)
    allpr = d[d.group == "all"].set_index("month").opened
    d["share_of_all_pr_pct"] = (100 * d.opened / d.month.map(allpr)).round(4)
    d["merge_rate_pct"] = (100 * d.merged / d.opened.where(d.opened > 0)).round(2)
    agents = d[d.group != "all"].groupby("month").opened.sum()
    tot = pd.DataFrame({"month": agents.index, "group": "agents_total", "opened": agents.values,
                        "merged": d[d.group != "all"].groupby("month").merged.sum().values})
    tot["share_of_all_pr_pct"] = (100 * tot.opened / tot.month.map(allpr)).round(4)
    tot["merge_rate_pct"] = (100 * tot.merged / tot.opened.where(tot.opened > 0)).round(2)
    out = pd.concat([d.drop(columns=["incomplete", "fetched_utc"]), tot]).sort_values(["month", "group"])
    out.to_csv(OUT.with_name("search_agent_share.csv"), index=False)
    print(out.pivot(index="month", columns="group", values="share_of_all_pr_pct").to_string())
    print(out.pivot(index="month", columns="group", values="merge_rate_pct").to_string())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-01")
    ap.add_argument("--end", default="2026-11")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.summarize:
        summarize()
        return
    agents: dict[str, str] = yaml.safe_load(CFG.read_text())["agents"]
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    groups = {"all": ""} | {k: f"author:{v} " for k, v in agents.items()}
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "group", "opened", "merged", "incomplete", "fetched_utc"])
        w.writeheader()
        for mon, rng in months(a.start, a.end):
            for g, qual in groups.items():
                o = get(sess, "issues", f"is:pr {qual}created:{rng}")
                m = get(sess, "issues", f"is:pr is:merged {qual}created:{rng}")
                row = {"month": mon, "group": g, "opened": o["total_count"], "merged": m["total_count"],
                       "incomplete": o["incomplete_results"] or m["incomplete_results"],
                       "fetched_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
                w.writerow(row)
                fh.flush()
                print(row, flush=True)


if __name__ == "__main__":
    main()
