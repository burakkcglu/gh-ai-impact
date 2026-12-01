#!/usr/bin/env bash
# Tüm örneklemi indirir (kaldığı yerden devam eder). Kayıt: results/logs/download_log.csv
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=src .venv/bin/python -m ghai.sampling
PYTHONPATH=src .venv/bin/python -m ghai.download --workers 6
