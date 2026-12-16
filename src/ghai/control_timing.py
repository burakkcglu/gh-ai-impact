"""Kontrol repoları: AI izli commit'ler günün hangi saatinde, haftanın hangi gününde yazılıyor?

Yazar tarihi (%aI) yazarın kendi saat dilimiyle kaydedilir: saat ve gün yazarın yerel saatine göredir.
(Saat dilimi bilgisayar ayarından gelir; yanlış ayarlı makineler gürültü ekler.)
Karşılaştırma: yalnız aynı dönemde (ilk AI izli commit'ten itibaren) hem AI izli hem izsiz commit'i olan yazarlar;
AI izli commit'ler vs aynı yazarların diğer commit'leri.
AI izi: results/tables/control_ai_commits.csv.

Çıktı: results/tables/control_timing.csv (repo × grup × ölçü). Kullanım: python -m ghai.control_timing
"""
from __future__ import annotations

import subprocess
from datetime import datetime

import pandas as pd
import yaml

from .sampling import ROOT

T = ROOT / "results" / "tables"


def main() -> None:
    cfg = yaml.safe_load((ROOT / "configs" / "control_repos.yaml").read_text())
    ai = pd.read_csv(T / "control_ai_commits.csv")
    rows = []
    for r in cfg["repos"]:
        name = r["name"]
        shas = set(ai[ai.repo == name].sha)
        if len(shas) < 200:
            continue
        out = subprocess.run(["git", "-C", str(ROOT / "repos_control" / f"{name}.git"), "log", "--no-merges",
                              "--since=2024-06-01", "--format=%H %aI %ae"], capture_output=True, text=True).stdout
        recs = []
        for line in out.splitlines():
            sha, ad, ae = line.split(" ", 2)
            dt = datetime.fromisoformat(ad)
            recs.append((sha in shas, dt, ae.lower()))
        d = pd.DataFrame(recs, columns=["ai", "dt", "email"])
        start = d[d.ai].dt.min()
        d = d[d.dt >= start]
        both = set(d[d.ai].email) & set(d[~d.ai].email)  # her iki tür commit'i de olan yazarlar
        d = d[d.email.isin(both)]
        d["hour"] = d.dt.map(lambda x: x.hour)
        d["weekend"] = d.dt.map(lambda x: x.weekday() >= 5)
        d["night"] = d.hour.isin([22, 23, 0, 1, 2, 3, 4, 5])
        d["office"] = d.hour.between(9, 17)
        for k, g in d.groupby("ai"):
            rows.append({"repo": name, "ai_marked": k, "commits": len(g), "authors": g.email.nunique(),
                         "weekend_pct": round(100 * g.weekend.mean(), 2), "night_22_06_pct": round(100 * g.night.mean(), 2),
                         "office_09_17_pct": round(100 * g.office.mean(), 2)})
    out = pd.DataFrame(rows)
    out.to_csv(T / "control_timing.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
