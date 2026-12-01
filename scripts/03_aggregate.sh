#!/usr/bin/env bash
# Tam veri kontrolü, aylık tablolar ve figürler.
set -euo pipefail
cd "$(dirname "$0")/.."
export SPARK_LOCAL_DIRS="$PWD/data/spark-tmp"  # /tmp kotası shuffle için yetmiyor
export PYTHONPATH=src
.venv/bin/python -m ghai.full_check
.venv/bin/python -m ghai.aggregate
.venv/bin/python -m ghai.plots
