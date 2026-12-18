"""Ekip etiketlemesi için katmanlı örnek ve kişi başına birer Excel dosyası.

Örnek: her kural × araç katmanından rastgele satır (repo başına en fazla bir), ayrıca işaretsiz commit ve PR'lar.
Ortak 30 satırı üç kişi de etiketler (uyuşma ölçümü); kalanı eşit bölünür. Hangi kuralın yakaladığı dosyalarda YAZMAZ.
Katman büyüklükleri (pop) anahtarda durur; precision katman ağırlığıyla hesaplanır.

Kullanım: python -m ghai.label_sheet make    -> data/labels/etiket_<kişi>.xlsx, data/labels/key.csv (git dışı)
          python -m ghai.label_sheet score   -> results/tables/label_team_precision.csv, label_team_agreement.csv
"""
from __future__ import annotations

import argparse
import csv
import random
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from .sampling import ROOT

SEED = 2026
PEOPLE = ("burak", "hasan", "ahmet")
N_SHARED = 30
OUT = ROOT / "data" / "labels"
TOOLS = ("claude", "copilot", "cursor", "codex", "gemini", "devin", "jules", "aider", "lovable", "diger")
ALIAS = {"google-labs": "jules", "google labs": "jules"}  # Jules bir Google Labs aracı (google-labs-jules[bot])
# (tür, araç) -> örnek sayısı; popülasyon küçükse eldeki kadar alınır
QUOTA = {
    "trailer": {"claude": 16, "copilot": 10, "cursor": 8, "codex": 4, "gemini": 6, "devin": 6, "jules": 4, "aider": 6},
    "author": {"copilot": 4, "cursor": 4, "lovable": 4, "claude": 2, "jules": 2, "devin": 2},
    "branch": {"codex": 12, "copilot": 4, "cursor": 8, "claude": 6, "devin": 2},  # yalnız insan hesabının açtığı PR'lar
    "login": {"copilot": 6, "devin": 4, "jules": 4, "claude": 2},
    "unflagged_commit": {"none": 14},
    "unflagged_pr": {"none": 10},
}
GUIDE = [
    "Her satır bir commit ya da bir pull request (PR). Yalnız sarı sütunları doldur.",
    "",
    "AI var mı?",
    "  1 = Bu commit/PR'ın yazılmasında bir AI kodlama aracı kullanıldığına dair açık iz var.",
    "  0 = Böyle bir iz yok, ya da iz yanıltıcı (ör. kişinin adı Jules, PR bir AI ürünü hakkında ama AI yazmamış).",
    "  ? = Karar veremedim.",
    "",
    "Hangi araç?  AI var mı = 1 ise listeden seç. Birden fazla araç varsa en belirginini seç, diğerini nota yaz.",
    "",
    "Bakılacak yerler: metindeki Co-authored-by / Generated with satırları, yazar ya da hesap adı, dal adı, başlık.",
    "Emin değilsen bağlantıyı aç ve PR/commit sayfasına bak. Sayfa silinmişse eldeki metne göre karar ver, nota 'silinmiş' yaz.",
    "Üslup tek başına kanıt değildir: düzgün ya da uzun yazılmış bir mesaj için 1 verme.",
    "Birbirinize danışmadan doldurun; 30 satır herkeste ortak ve uyuşma oranı bunlardan ölçülecek.",
]


def sample() -> list[dict]:
    from pyspark.sql import functions as F

    from . import signals
    from .etl import spark_session
    spark = spark_session("local[*]", "ghai-label-sheet")
    p = ROOT / "data" / "parquet"
    c = spark.read.parquet(str(p / "commits")).filter("is_distinct")
    for n, col in signals.commit_flags(F.col("message")).items():  # güncel regex
        c = c.withColumn(n, col)
    pr = spark.read.parquet(str(p / "events")).filter("type = 'PullRequestEvent' and action = 'opened'")
    late = "created_at >= '2025-06-01'"  # işaretsizler AI kullanımının yaygın olduğu dönemden
    rows: list[dict] = []

    def take(df, stratum: str, tool: str, n: int, kind: str) -> None:
        pop = df.count()
        for r in df.dropDuplicates(["repo"]).orderBy(F.rand(SEED)).limit(n).collect():
            if kind == "commit":
                link, who, where, text = f"https://github.com/{r['repo']}/commit/{r['sha']}", r["author_name"], "", r["message"]
            else:
                link, who, where, text = (f"https://github.com/{r['repo']}/pull/{r['pr_number']}", r["pr_author"],
                                          r["pr_head_ref"], r["pr_title"])
            rows.append({"stratum": stratum, "tool": tool, "pop": pop, "kind": kind, "date": str(r["created_at"])[:10],
                         "repo": r["repo"], "who": who, "branch": where, "text": text or "", "link": link})

    marked = c.filter("ai_any or ai_author_tool is not null").cache()
    prs = pr.filter("pr_branch_tool is not null or pr_agent_login_tool is not null").cache()
    for t, n in QUOTA["trailer"].items():
        take(marked.filter(f"ai_{t}"), "trailer", t, n, "commit")
    for t, n in QUOTA["author"].items():
        take(marked.filter(f"not ai_any and ai_author_tool = '{t}'"), "author", t, n, "commit")
    for t, n in QUOTA["branch"].items():
        take(prs.filter(f"pr_branch_tool = '{t}' and pr_agent_login_tool is null"), "branch", t, n, "pr")
    for t, n in QUOTA["login"].items():
        take(prs.filter(f"pr_agent_login_tool = '{t}'"), "login", t, n, "pr")
    take(c.filter(f"not ai_any and ai_author_tool is null and actor_class = 'human' and {late}"),
         "unflagged_commit", "none", QUOTA["unflagged_commit"]["none"], "commit")
    take(pr.filter(f"pr_branch_tool is null and pr_agent_login_tool is null and pr_author_class = 'human' and {late}"),
         "unflagged_pr", "none", QUOTA["unflagged_pr"]["none"], "pr")
    spark.stop()
    return rows


def assign(rows: list[dict]) -> None:
    """Ortak satırlar katmanlara yayılır (katman sırasında eşit aralıkla); kalanı sırayla kişilere dağıtılır."""
    rng = random.Random(SEED)
    rows.sort(key=lambda r: (r["stratum"], r["tool"]))
    step = len(rows) / N_SHARED
    shared = {int(i * step) for i in range(N_SHARED)}
    rest = [i for i in range(len(rows)) if i not in shared]
    for i in shared:
        rows[i]["people"] = "+".join(PEOPLE)
    for k, i in enumerate(rest):  # katman sırasında dönüşümlü: herkes her katmandan görür
        rows[i]["people"] = PEOPLE[k % len(PEOPLE)]
    rng.shuffle(rows)
    for i, r in enumerate(rows, 1):
        r["id"] = i


CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def workbook(person: str, rows: list[dict], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    g = wb.active
    g.title = "Nasıl"
    g.column_dimensions["A"].width = 120
    for i, line in enumerate(GUIDE, 1):
        g.cell(i, 1, line).alignment = Alignment(wrap_text=True)
        if line.endswith("?") or i == 1:
            g.cell(i, 1).font = Font(bold=True)
    ws = wb.create_sheet("Etiketler")
    heads = [("id", 5), ("AI var mı? (1/0/?)", 11), ("Hangi araç?", 12), ("Not", 22), ("Tür", 8), ("Tarih", 11),
             ("Repo", 26), ("Yazar / hesap", 20), ("Dal", 24), ("Metin", 80), ("Bağlantı", 30)]
    fill = PatternFill("solid", fgColor="FFF2CC")
    for j, (h, w) in enumerate(heads, 1):
        x = ws.cell(1, j, h)
        x.font, x.alignment = Font(bold=True), Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[x.column_letter].width = w
    for i, r in enumerate(rows, 2):
        text = CTRL.sub("", r["text"])
        # uzun mesajda imza satırları sonda: baş ve son gösterilir
        if len(text) > 1500:
            text = text[:800] + "\n[... kısaltıldı ...]\n" + text[-650:]
        vals = [r["id"], None, None, None, "commit" if r["kind"] == "commit" else "PR", r["date"], r["repo"],
                CTRL.sub("", r["who"] or ""), CTRL.sub("", r["branch"] or ""), text, r["link"]]
        for j, v in enumerate(vals, 1):
            x = ws.cell(i, j, v)
            if isinstance(v, str):
                x.data_type = "s"  # '=' ile başlayan metin formül sayılmasın
            x.alignment = Alignment(wrap_text=True, vertical="top")
            if j in (2, 3, 4):
                x.fill = fill
        ws.cell(i, 11).hyperlink = r["link"]
        ws.cell(i, 11).font = Font(color="0563C1", underline="single")
        ws.row_dimensions[i].height = min(300, 15 * max(2, sum(1 + len(s) // 85 for s in text.split("\n"))))
    n = len(rows) + 1
    a = DataValidation(type="list", formula1='"1,0,?"', allow_blank=True)
    b = DataValidation(type="list", formula1='"' + ",".join(TOOLS) + '"', allow_blank=True)
    ws.add_data_validation(a), ws.add_data_validation(b)
    a.add(f"B2:B{n}"), b.add(f"C2:C{n}")
    ws.freeze_panes = "E2"
    wb.save(path)


def make() -> None:
    if any(OUT.glob("etiket_*.xlsx")):
        raise SystemExit(f"{OUT} içinde etiket dosyası var; üzerine yazılmadı.")
    OUT.mkdir(parents=True, exist_ok=True)
    rows = sample()
    assign(rows)
    with open(OUT / "key.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, ["id", "people", "stratum", "tool", "pop", "kind", "date", "repo", "link"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    for who in PEOPLE:
        mine = [r for r in rows if who in r["people"].split("+")]
        workbook(who, mine, OUT / f"etiket_{who}.xlsx")
        print(who, len(mine), "satır")
    print("toplam", len(rows), Counter(r["stratum"] for r in rows))


def read_labels() -> dict[str, dict[int, tuple[str, str]]]:
    from openpyxl import load_workbook
    out: dict[str, dict[int, tuple[str, str]]] = {}
    for who in PEOPLE:
        f = OUT / f"etiket_{who}.xlsx"
        if not f.exists():
            continue
        ws = load_workbook(f, read_only=True)["Etiketler"]
        got = {}
        for r in ws.iter_rows(min_row=2, max_col=4, values_only=True):
            if r[0] is None or r[1] is None:
                continue
            v = str(r[1]).strip().removesuffix(".0")
            if v not in ("1", "0", "?"):
                raise SystemExit(f"{f.name} satır id={r[0]}: geçersiz değer {v!r}")
            tool, note = str(r[2] or "").strip().lower(), str(r[3] or "").strip().lower() if len(r) > 3 else ""
            note = ALIAS.get(note, note)
            if tool == "diger" and note in TOOLS:  # bazı etiketçiler aracı "diger" seçip adını nota yazdı
                tool = note
            got[int(r[0])] = (v, tool)
        out[who] = got
        print(who, len(got), "etiket")
    return out


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return 0.0, 100.0
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return 100 * (c - h) / d, 100 * (c + h) / d


def score() -> None:
    from .full_check import write
    with open(OUT / "key.csv", newline="") as fh:
        key = {int(r["id"]): r for r in csv.DictReader(fh)}
    lab = read_labels()
    votes: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for got in lab.values():
        for i, v in got.items():
            votes[i].append(v)
    agg: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for i, vs in votes.items():
        top = Counter(v for v, _ in vs).most_common()
        v = top[0][0] if len(top) == 1 or top[0][1] > top[1][1] else "?"  # çoğunluk; eşitlikte belirsiz
        k = key[i]
        for g in ((k["stratum"], k["tool"]), (k["stratum"], "all")):
            agg[g]["n"] += 1
            agg[g][v] += 1
            agg[g]["tool"] += v == "1" and any(t == k["tool"] for x, t in vs if x == "1")
    rows = []
    for (s, t), c in sorted(agg.items()):
        lo, hi = wilson(c["1"], c["n"] - c["?"])
        rows.append({"stratum": s, "tool": t, "population": sum({k["tool"]: int(k["pop"]) for k in key.values()
                     if k["stratum"] == s and t in ("all", k["tool"])}.values()),
                     "n": c["n"], "ai": c["1"], "not_ai": c["0"], "uncertain": c["?"], "tool_correct": c["tool"],
                     "ai_pct": round(100 * c["1"] / max(1, c["n"] - c["?"]), 1), "ci95_low": round(lo, 1), "ci95_high": round(hi, 1)})
    # araç katmanları popülasyon payıyla tartılır (nadir araçlar örnekte fazla temsil edildi); belirsizler paydadan çıkar
    for s in sorted({r["stratum"] for r in rows}):
        part = [r for r in rows if r["stratum"] == s and r["tool"] != "all" and r["n"] > r["uncertain"]]
        pop = sum(r["population"] for r in part)
        if part and pop:
            rows.append({"stratum": s, "tool": "weighted", "population": pop, "n": sum(r["n"] for r in part),
                         "ai": "", "not_ai": "", "uncertain": "", "tool_correct": "",
                         "ai_pct": round(sum(r["population"] * r["ai_pct"] for r in part) / pop, 1), "ci95_low": "", "ci95_high": ""})
    write(ROOT / "results" / "tables", "label_team_precision.csv", rows)
    ag = []
    for a, b in combinations(lab, 2):
        ids = [i for i in lab[a] if i in lab[b]]
        if not ids:
            continue
        x, y = [lab[a][i][0] for i in ids], [lab[b][i][0] for i in ids]
        po = sum(p == q for p, q in zip(x, y)) / len(ids)
        pe = sum(x.count(v) * y.count(v) for v in "10?") / len(ids) ** 2
        ag.append({"pair": f"annotator{list(lab).index(a) + 1}-annotator{list(lab).index(b) + 1}", "n": len(ids),
                   "agreement_pct": round(100 * po, 1), "cohen_kappa": round((po - pe) / (1 - pe), 3) if pe < 1 else ""})
    if ag:
        write(ROOT / "results" / "tables", "label_team_agreement.csv", ag)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("make", "score"))
    {"make": make, "score": score}[ap.parse_args().step]()
