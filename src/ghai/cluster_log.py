"""Cluster kaynaklarının açık kalma süresi ve tahmini maliyeti -> results/bench/cluster_log.csv.

Kullanım: python -m ghai.cluster_log start <etiket> <kaynak> [<kaynak> ...]
          python -m ghai.cluster_log end <etiket> [--note ...]
Kaynak adları configs/azure_cluster.yaml içindeki price_usd_per_hour anahtarlarıdır (ör. Standard_D2as_v4).
Maliyet liste fiyatıyla tahmindir; faturadaki gerçek tutar ayrıca kontrol edilir.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone

import yaml

from .sampling import ROOT

CFG = ROOT / "configs" / "azure_cluster.yaml"
STATE = ROOT / "data" / "cluster" / "state.json"
LOG = ROOT / "results" / "bench" / "cluster_log.csv"


def now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["start", "end"])
    ap.add_argument("label")
    ap.add_argument("resources", nargs="*")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    STATE.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    prices = yaml.safe_load(CFG.read_text())["price_usd_per_hour"]
    if a.action == "start":
        unknown = [r for r in a.resources if r not in prices]
        if unknown:
            raise SystemExit(f"fiyatı yok: {unknown}")
        state[a.label] = {"start": now().isoformat(), "resources": a.resources}
    else:
        s = state.pop(a.label)
        start, end = datetime.fromisoformat(s["start"]), now()
        hours = (end - start).total_seconds() / 3600
        rate = sum(prices[r] for r in s["resources"])
        row = {"label": a.label, "start_utc": s["start"], "end_utc": end.isoformat(), "hours": round(hours, 3),
               "resources": " ".join(s["resources"]), "usd_per_hour": round(rate, 4),
               "est_cost_usd": round(hours * rate, 3), "note": a.note}
        new = not LOG.exists()
        with open(LOG, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)
        print(json.dumps(row))
    STATE.write_text(json.dumps(state, indent=1))


if __name__ == "__main__":
    main()
