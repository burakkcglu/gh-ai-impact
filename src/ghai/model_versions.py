"""Kontrol repolarındaki AI beyan satırlarından model adı ve sürümü (Opus 4.6 / 5.5 milestone'ları için).

Linux, LLVM, nixpkgs ve FreeBSD'de AI katkısı trailer satırıyla beyan ediliyor (Assisted-by, Co-authored-by, ...)
ve değer çoğunlukla aracı ve modeli adlandırıyor: "Claude:claude-opus-4-6", "Claude Opus 5.5" gibi.
Bu modül her commit'te adı geçen Claude modellerini (aile + sürüm) bulur ve aylık sayar.

Tanımlar:
- AI trailer: TRAILER anahtarlarından biri ve değerinde VENDOR kalıplarından biri.
- Claude sürümlü: değerde "opus|sonnet|haiku|fable|mythos" + sürüm numarası (örn. opus-4-6, Opus 4.6, Opus 5).
  Bir commit birden çok model adlandırabilir; her modele bir kez sayılır.
- Tarih: commit date (control_repos.py'deki author date değil). Trailer son revizyonda eklenir; rebase author
  date'i korur, bu yüzden author date'e göre bazı commit'ler modelin çıkışından önceye düşer (Opus 5.5'te 25,
  hepsinin commit date'i çıkıştan sonra). Geleceğe tarihli commit'ler atlanır.
- Linux 2026-08-03'ten sonra "Assisted-by: LLM" kullanıyor (model adı yok); bunlar AI trailer sayılır,
  sürümlü sayılmaz.

Kullanım: python -m ghai.model_versions [--since 2025-01-01]
Çıktı: results/tables/control_model_mentions.csv (repo, month, model, commits)
       results/tables/control_model_firstseen.csv (model, çıkış tarihi [configs/model_releases.yaml], ilk görülme,
       çıkıştan önceki commit sayısı)
"""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict

import yaml

import subprocess
from pathlib import Path
from typing import Iterator

from .control_repos import TODAY
from .sampling import ROOT

T = ROOT / "results" / "tables"
REPOS = ["linux", "llvm-project", "nixpkgs", "freebsd-src", "qemu"]
TRAILER = re.compile(r"(?im)^[ \t]*(assisted-by|co-authored-by|co-developed-by|generated-by|ai-used-for|ai-assisted-by)"
                     r"[ \t]*:(.*)$")
VENDOR = re.compile(r"(?i)\b(claude|anthropic|opus|sonnet|haiku|fable|mythos|gpt|openai|codex|chatgpt|gemini|"
                    r"antigravity|copilot|cursor|llm|devin|jules|qwen|deepseek|kimi|grok|mistral|aider)\b")
# "opus-4-6", "Opus 4.6", "opus 5", "Claude-Opus-4.8"; tarih eki (opus-4-6-20260205) sürüme karışmasın diye
# küçük sürüm tek hane ve ardından rakam gelmez.
MODEL = re.compile(r"(?i)\b(opus|sonnet|haiku|fable|mythos)[\s_:\-]*(\d)(?:[.\-_](\d)(?!\d))?")
# eski adlandırma: "claude-3-7-sonnet", "Claude 3.5 Sonnet"
MODEL_OLD = re.compile(r"(?i)\bclaude[\s\-]*(\d)[.\-](\d)[\s\-]*(opus|sonnet|haiku)\b")


def commits(repo: Path, since: str) -> Iterator[tuple[str, str, str]]:
    """(sha, commit_date, message); merge'ler hariç."""
    p = subprocess.Popen(["git", "-C", str(repo), "log", "--no-merges", f"--since={since}",
                          "--format=%H%x1f%cI%x1f%B%x1e"], stdout=subprocess.PIPE)
    assert p.stdout
    buf = b""
    for chunk in iter(lambda: p.stdout.read(1 << 20), b""):
        buf += chunk
        *recs, buf = buf.split(b"\x1e")
        for r in recs:
            f = r.decode("utf-8", "replace").lstrip("\n").split("\x1f", 2)
            if len(f) == 3:
                yield f[0], f[1], f[2]
    p.wait()


def models_in(value: str) -> set[str]:
    out = {f"{f.lower()} {a}" + (f".{b}" if b and b != "0" else "") for f, a, b in MODEL.findall(value)}
    out |= {f"{f.lower()} {a}.{b}" for a, b, f in MODEL_OLD.findall(value)}
    return out


def release_dates() -> dict[str, str]:
    """configs/model_releases.yaml: 'opus 4.6' -> '2026-02-05'."""
    return yaml.safe_load((ROOT / "configs" / "model_releases.yaml").read_text())["releases"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2025-01-01")
    a = ap.parse_args()
    counts: Counter[tuple[str, str, str]] = Counter()
    first: dict[str, str] = {}
    dated: dict[str, list[str]] = defaultdict(list)  # model -> author dates
    for repo in REPOS:
        n_ai = 0
        for sha, date, msg in commits(ROOT / "repos_control" / f"{repo}.git", a.since):
            d = date[:10]
            if d < a.since or d > TODAY:
                continue
            vals = [v for _k, v in TRAILER.findall(msg) if VENDOR.search(v)]
            if not vals:
                continue
            n_ai += 1
            mon = d[:7]
            counts[(repo, mon, "_ai_trailer")] += 1
            if any(re.search(r"(?i)claude|anthropic|opus|sonnet|haiku|fable|mythos", v) for v in vals):
                counts[(repo, mon, "_claude")] += 1
            ms = set().union(*(models_in(v) for v in vals))
            if ms:
                counts[(repo, mon, "_claude_versioned")] += 1
            for m in ms:
                counts[(repo, mon, m)] += 1
                dated[m].append(d)
                first[m] = min(first.get(m, d), d)
        print(f"{repo}: {n_ai} commits with an AI trailer", flush=True)
    with open(T / "control_model_mentions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "month", "model", "commits"])
        for (repo, mon, m), n in sorted(counts.items()):
            w.writerow([repo, mon, m, n])
    rel = release_dates()
    with open(T / "control_model_firstseen.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "release_date", "first_seen", "commits_total", "commits_before_release"])
        for m in sorted(first, key=lambda x: (first[x], x)):
            r = rel.get(m, "")
            before = sum(d < r for d in dated[m]) if r else ""
            w.writerow([m, r, first[m], len(dated[m]), before])


if __name__ == "__main__":
    main()
