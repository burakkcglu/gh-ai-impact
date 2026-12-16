"""GitHub Search API: yazan × inceleme, 2025–2026 (GH Archive'da PR yazarı Kasım 2025'ten itibaren yok).

Yazar grupları dal önekiyle (Kasım 2026'da Copilot PR'larının çoğu kullanıcı hesabıyla açılıyor; dal adı aynı):
  all (tüm PR'lar), copilot (`head:copilot/`), claude (`head:claude/`), codex (`head:codex/`), cursor (`head:cursor/`).
  "Diğer" = all − dört grubun toplamı (çakışma yok sayılır).
Her grup ve ay için: toplam, karar review'u alan (`-review:none`: yalnız onay veya değişiklik isteği; yorum
review'ları "none" sayılıyor, bkz. notes/review_bots.md), AI botunun incelediği (`reviewed-by:app/<slug>` OR,
configs/review_bots.yaml search_apps). AI botlarının review'ları neredeyse hep yorum olduğundan iki küme iç içe değil;
ikisi de grubun tüm PR'larına bölünür. Search API'de "insan review'u" filtresi yok; karar review'u çoğunlukla insan.
Ajanın kendi review botu (ör. claude/ dalında claude app) AI review sayılır.
PR'ın bugüne kadarki tüm geçmişi sayılır; son aylar sağdan sansürlü.

Çıktı: results/tables/search_review_matrix.csv. Kullanım: python -m ghai.search_review_matrix [--start 2025-01 --end 2026-11]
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

OUT = ROOT / "results" / "tables" / "search_review_matrix.csv"
GROUPS = {"all": "", "copilot": "head:copilot/", "claude": "head:claude/", "codex": "head:codex/", "cursor": "head:cursor/"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-01")
    ap.add_argument("--end", default="2026-11")
    a = ap.parse_args()
    apps = yaml.safe_load((ROOT / "configs" / "review_bots.yaml").read_text())["search_apps"]
    ai_q = " ".join(f"reviewed-by:app/{s}" for s in apps.values())
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                         "X-GitHub-Api-Version": "2022-11-28"})
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "group", "prs", "reviewed", "ai_reviewed", "incomplete", "fetched_utc"])
        w.writeheader()
        for mon, rng in months(a.start, a.end):
            for g, qual in GROUPS.items():
                base = f"is:pr {qual} created:{rng}".replace("  ", " ")
                t, r, x = (get(sess, "issues", q) for q in (base, f"{base} -review:none", f"{base} {ai_q}"))
                w.writerow({"month": mon, "group": g, "prs": t["total_count"], "reviewed": r["total_count"],
                            "ai_reviewed": x["total_count"],
                            "incomplete": t["incomplete_results"] or r["incomplete_results"] or x["incomplete_results"],
                            "fetched_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat()})
                fh.flush()
            print(mon, flush=True)


if __name__ == "__main__":
    main()
