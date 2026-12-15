"""Kontrol repoları: git log'dan aylık commit, katkıcı, mesaj üslubu ve AI izi (Ocak 2021 – bugün).

Üslup ölçüleri ablation.py ile aynı tanımlar (trailer satırları silinerek ölçülür). Merge commit'leri çıkarılır.
AI izi: configs/ai_signatures.yaml commit_message kalıpları + commit_author_names (yazar adı),
ayrıca configs/control_repos.yaml disclosure_trailers (AI-used-for, Assisted-by, Generated-by).
Tarih: author date (yamanın yazıldığı zaman; QEMU/Wine'da commit date birleştirme zamanıdır).
Katkıcı sayısı: ayda farklı yazar e-postası; e-postalar dosyaya yazılmaz.

Kullanım: python -m ghai.control_repos [--since 2021-01-01]
Çıktı: results/tables/control_monthly.csv, results/tables/control_ai_commits.csv
"""
from __future__ import annotations

import argparse
import csv
import re
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Iterator

import yaml

from .sampling import ROOT

CFG = ROOT / "configs"
T = ROOT / "results" / "tables"
# ablation.py ile aynı tanımlar
STRIP = [re.compile(r"(?im)^[ \t]*(co-authored-by|signed-off-by|reviewed-by|change-id)[ \t]*:.*$"),
         re.compile(r"(?im)^.*generated with \[?claude code.*$")]
CONVENTIONAL = re.compile(r"(?i)^(feat|fix|chore|docs|refactor|test|tests|style|perf|build|ci|revert)(\([^)]*\))?!?: ")
BULLET = re.compile(r"(?m)^[ \t]*[-*•][ \t]+\S")
MULTILINE = re.compile(r"\n\s*\S")
TODAY = __import__("datetime").date.today().isoformat()


def commits(repo: Path, since: str) -> Iterator[tuple[str, str, str, str, str]]:
    """(sha, author_date, author_name, author_email, message); merge'ler hariç."""
    p = subprocess.Popen(["git", "-C", str(repo), "log", "--no-merges", f"--since={since}",
                          "--format=%H%x1f%aI%x1f%an%x1f%ae%x1f%B%x1e"], stdout=subprocess.PIPE)
    assert p.stdout
    buf = b""
    for chunk in iter(lambda: p.stdout.read(1 << 20), b""):
        buf += chunk
        *recs, buf = buf.split(b"\x1e")
        for r in recs:
            f = r.decode("utf-8", "replace").lstrip("\n").split("\x1f", 4)
            if len(f) == 5:
                yield f[0], f[1], f[2], f[3], f[4]
    p.wait()


def clean(msg: str) -> str:
    for p in STRIP:
        msg = p.sub("", msg)
    return re.sub(r"(?i)^aider:[ \t]*", "", msg).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2021-01-01")
    a = ap.parse_args()
    cfg = yaml.safe_load((CFG / "control_repos.yaml").read_text())
    sig = yaml.safe_load((CFG / "ai_signatures.yaml").read_text())
    tools = {t: [re.compile(p) for p in ps] for t, ps in sig["commit_message"].items()}
    names = {n.lower(): t for t, ns in sig["commit_author_names"].items() for n in ns}
    disc = {k: re.compile(v) for k, v in cfg["disclosure_trailers"].items()}
    monthly, marked = [], []
    for r in cfg["repos"]:
        repo = ROOT / "repos_control" / f"{r['name']}.git"
        acc: dict[str, dict] = defaultdict(lambda: {"n": 0, "authors": set(), "chars": [], "subj": [], "multi": 0,
                                                    "conv": 0, "bullet": 0, "ai_marked": 0, "ai_author": 0}
                                           | {f"disc_{k}": 0 for k in disc})
        for sha, date, an, ae, msg in commits(repo, a.since):
            if date[:10] < a.since or date[:10] > TODAY:  # --since commit tarihine bakar; gelecek tarihli = bozuk
                continue
            m = acc[date[:7]]
            cm = clean(msg)
            m["n"] += 1
            m["authors"].add(ae.lower())
            m["chars"].append(len(cm))
            m["subj"].append(len(cm.split("\n", 1)[0]))
            m["multi"] += bool(MULTILINE.search(cm))
            m["conv"] += bool(CONVENTIONAL.search(cm))
            m["bullet"] += bool(BULLET.search(cm))
            hit = [t for t, ps in tools.items() if any(p.search(msg) for p in ps)]
            atool = names.get(an.lower())
            dhit = [k for k, p in disc.items() if p.search(msg)]
            m["ai_marked"] += bool(hit)
            m["ai_author"] += atool is not None
            for k in dhit:
                m[f"disc_{k}"] += 1
            if hit or atool or dhit:
                marked.append({"repo": r["name"], "sha": sha, "author_date": date, "tools": "+".join(hit),
                               "author_tool": atool or "", "disclosure": "+".join(dhit),
                               "subject": cm.split("\n", 1)[0][:120]})
        for mon in sorted(acc):
            m = acc[mon]
            n = m["n"]
            monthly.append({"repo": r["name"], "group": r["group"], "month": mon, "commits": n,
                            "authors": len(m["authors"]), "median_chars": statistics.median(m["chars"]),
                            "median_subject_chars": statistics.median(m["subj"]),
                            "multiline_pct": round(100 * m["multi"] / n, 2), "conventional_pct": round(100 * m["conv"] / n, 2),
                            "bullet_pct": round(100 * m["bullet"] / n, 2), "ai_marked": m["ai_marked"],
                            "ai_author": m["ai_author"], **{k: m[k] for k in m if k.startswith("disc_")}})
        tot = sum(acc[x]["n"] for x in acc)
        print(f"{r['name']}: {tot} commits, {sum(acc[x]['ai_marked'] for x in acc)} AI-marked", flush=True)
    for name, rows in (("control_monthly.csv", monthly), ("control_ai_commits.csv", marked)):
        with open(T / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
