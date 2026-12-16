"""Kontrol repoları: AI izli commit'ler daha sık geri alınıyor mu?

Geri alma tespiti (commit mesajından, git log):
  - "This reverts commit <sha>"  (git revert'in standart satırı; kısa sha da eşlenir)
  - "Reverts <owner>/<repo>#<n>" ve "Revert ... (#<n>)" biçimleri: PR numarası, o PR'ı birleştiren commit'e eşlenir
    (squash merge'de konu satırı "(#<n>)" ile biter; LLVM böyle).
AI izi: results/tables/control_ai_commits.csv (ghai.control_repos; trailer, yazar adı veya beyan satırı).

Eşit gözlem süresi: bir commit, commit tarihinden sonra W gün içinde geri alındıysa "W günde geri alındı".
Yalnız commit tarihi bugün - W günden önce olanlar sayılır. Dönem: repoda ilk AI izli commit'in ayından itibaren.
Karşılaştırma aynı repo ve aynı dönemde; ayrıca yalnız en az bir AI izli commit'i olan yazarların commit'leri içinde
(aynı geliştirici). Tarih: commit date (%cI).

Oranlar %95 Wilson aralığıyla. Çıktı: results/tables/control_reverts.csv. Kullanım: python -m ghai.control_reverts [--windows 30 90]
"""
from __future__ import annotations

import argparse
import re
import subprocess
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import yaml

from .sampling import ROOT

T = ROOT / "results" / "tables"
REV_SHA = re.compile(r"(?i)this reverts commit ([0-9a-f]{7,40})")
REV_PR = re.compile(r"(?i)^reverts? [\w.-]+/[\w.-]+#(\d+)", re.M)
SUBJ_PR = re.compile(r"\(#(\d+)\)\s*$")
IS_REVERT = re.compile(r'(?i)^revert\b|^reapply\b')


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Binom oranı için %95 Wilson aralığı (yüzde)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return (round(100 * (c - h), 3), round(100 * (c + h), 3))


def log(repo: Path, since: str):
    """(sha, commit_date, author_email, subject, body); merge'ler hariç."""
    p = subprocess.Popen(["git", "-C", str(repo), "log", "--no-merges", f"--since={since}",
                          "--format=%H%x1f%cI%x1f%ae%x1f%s%x1f%B%x1e"], stdout=subprocess.PIPE)
    assert p.stdout
    buf = b""
    for chunk in iter(lambda: p.stdout.read(1 << 20), b""):
        buf += chunk
        *recs, buf = buf.split(b"\x1e")
        for r in recs:
            f = r.decode("utf-8", "replace").lstrip("\n").split("\x1f", 4)
            if len(f) == 5:
                yield f
    p.wait()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2024-06-01")
    ap.add_argument("--windows", type=int, nargs="+", default=[30, 90])
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "control_repos.yaml").read_text())
    ai = pd.read_csv(T / "control_ai_commits.csv")
    today = date.today()
    rows = []
    for r in cfg["repos"]:
        name = r["name"]
        ai_sha = set(ai[ai.repo == name].sha)
        if not ai_sha:
            continue
        commits = {}           # sha -> (date, email)
        pr_sha = {}            # PR numarası -> sha
        reverts = []           # (revert_date, hedef sha veya ('pr', n))
        for sha, cd, ae, subj, body in log(ROOT / "repos_control" / f"{name}.git", a.since):
            d = datetime.fromisoformat(cd).date()
            commits[sha] = (d, ae.lower())
            m = SUBJ_PR.search(subj)
            if m and not IS_REVERT.search(subj):
                pr_sha.setdefault(m.group(1), sha)
            if IS_REVERT.search(subj) or REV_SHA.search(body) or REV_PR.search(body):
                for s in REV_SHA.findall(body):
                    reverts.append((d, s.lower()))
                for n in REV_PR.findall(body):
                    reverts.append((d, ("pr", n)))
        # kısa sha'ları tam sha'ya çöz
        by_prefix = defaultdict(list)
        for s in commits:
            by_prefix[s[:7]].append(s)
        first_revert: dict[str, date] = {}
        unresolved = 0
        for d, tgt in reverts:
            if isinstance(tgt, tuple):
                full = pr_sha.get(tgt[1])
            else:
                cand = [s for s in by_prefix.get(tgt[:7], []) if s.startswith(tgt)]
                full = cand[0] if len(cand) == 1 else None
            if full is None:
                unresolved += 1
                continue
            if full not in first_revert or d < first_revert[full]:
                first_revert[full] = d
        ai_dates = [commits[s][0] for s in ai_sha if s in commits]
        if not ai_dates:
            continue
        start = min(ai_dates).replace(day=1)
        ai_authors = {commits[s][1] for s in ai_sha if s in commits}
        for w in a.windows:
            cutoff = today - timedelta(days=w)
            for scope in ("all", "same_authors"):
                cnt = {True: [0, 0], False: [0, 0]}
                for s, (d, ae) in commits.items():
                    if d < start or d > cutoff:
                        continue
                    if scope == "same_authors" and ae not in ai_authors:
                        continue
                    k = s in ai_sha
                    cnt[k][0] += 1
                    rd = first_revert.get(s)
                    cnt[k][1] += bool(rd and 0 <= (rd - d).days <= w)
                for k in (True, False):
                    n, rv = cnt[k]
                    rows.append({"repo": name, "group": r["group"], "window_days": w, "scope": scope,
                                 "ai_marked": k, "from_month": start.isoformat()[:7], "to_date": cutoff.isoformat(),
                                 "commits": n, "reverted": rv,
                                 "reverted_pct": round(100 * rv / n, 3) if n else None,
                                 "ci95_low": wilson(rv, n)[0], "ci95_high": wilson(rv, n)[1]})
        print(f"{name}: {len(commits)} commits, {len(reverts)} revert refs, {unresolved} unresolved, "
              f"{len(first_revert)} reverted commits, AI-marked in window {len(ai_dates)}", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(T / "control_reverts.csv", index=False)
    print(out[out.window_days == 90].to_string(index=False))


if __name__ == "__main__":
    main()
