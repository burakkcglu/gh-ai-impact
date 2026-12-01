"""results/bench/*.csv -> report/progress/bench_table.tex (LaTeX tablosu). Rakamlar elle girilmez."""
from __future__ import annotations

import csv

from .sampling import ROOT

B = ROOT / "results" / "bench"


def rd(n: str) -> list[dict]:
    with open(B / f"{n}.csv") as fh:
        return list(csv.DictReader(fh))


def line(name: str, labels: list[str], vals: list[str]) -> str:
    return f"{name} & {' / '.join(labels)} & {' / '.join(vals)} \\\\\n"


def main() -> None:
    p, s, c, k, py = (rd(n) for n in ("partitions", "shuffle", "caching", "cores", "python_baseline"))
    t = "\\begin{table}[t]\n\\caption{Local Spark runs on one machine (median of 3 runs, seconds)}\\label{tab:bench}\n"
    t += "\\centering\\footnotesize\\setlength{\\tabcolsep}{3pt}\n\\begin{tabular}{@{}lll@{}}\\toprule\nExperiment & Setting & Time (s)\\\\\\midrule\n"
    t += line("Repartition", [r["repartition"] for r in p], [r["median_s"] for r in p])
    for a, lab in (("true", "Shuffle part., AQE on"), ("false", "Shuffle part., AQE off")):
        x = [r for r in s if r["aqe"] == a]
        t += line(lab, [r["shuffle_partitions"] for r in x], [r["median_s"] for r in x])
    names = {"none": "none", "cache": "cache", "disk_only": "disk"}
    t += line("Caching", [names[r["mode"]] for r in c], [r["median_s"] for r in c])
    t += line("Cores (gz read)", [r["cores"] for r in k], [r["median_s"] for r in k])
    t += line("Plain Python", ["--"], [py[0]["median_s"]])
    t += "\\bottomrule\n\\end{tabular}\n\\end{table}\n"
    (ROOT / "report/progress/bench_table.tex").write_text(t)
    print(t)


if __name__ == "__main__":
    main()
