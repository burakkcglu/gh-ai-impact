"""configs/sampling.yaml kuralından örneklem URL listesini üretir.

Kullanım: python -m ghai.sampling [--out data/url_list.txt]
"""
from __future__ import annotations

import argparse
import calendar
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


@dataclass(frozen=True)
class Sample:
    day: date
    hour: int
    url: str

    @property
    def key(self) -> str:
        return f"{self.day.isoformat()}-{self.hour}"


def load_config(path: Path = ROOT / "configs" / "sampling.yaml") -> dict:
    return yaml.safe_load(path.read_text())


def sample_list(cfg: dict) -> list[Sample]:
    """Her ayın n'inci haftagününün seçili saatleri; hariç günler atlanır."""
    wd, nth = WEEKDAYS.index(cfg["weekday"]), cfg["nth_weekday"]
    y0, m0 = map(int, cfg["start_month"].split("-"))
    y1, m1 = map(int, cfg["end_month"].split("-"))
    excluded = set(cfg["exclude_dates"])
    out: list[Sample] = []
    for i in range(y0 * 12 + m0 - 1, y1 * 12 + m1):
        year, month = divmod(i, 12)
        days = [d for d in calendar.Calendar().itermonthdates(year, month + 1)
                if d.month == month + 1 and d.weekday() == wd]
        day = days[nth - 1]
        if day.isoformat() in excluded:
            continue
        for hour in cfg["hours_utc"]:
            out.append(Sample(day, hour, cfg["url_template"].format(date=day.isoformat(), hour=hour)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "url_list.txt")
    args = ap.parse_args()
    cfg = load_config()
    samples = sample_list(cfg)
    if len(samples) != cfg["expected_files"]:
        raise SystemExit(f"beklenen {cfg['expected_files']}, üretilen {len(samples)}")
    args.out.write_text("\n".join(s.url for s in samples) + "\n")
    print(f"{len(samples)} URL -> {args.out}")


if __name__ == "__main__":
    main()
