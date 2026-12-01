#!/usr/bin/env bash
# data/raw -> data/parquet. Kayıt: results/logs/etl_log.csv
set -euo pipefail
cd "$(dirname "$0")/.."
export SPARK_LOCAL_DIRS="$PWD/data/spark-tmp"  # /tmp kotası shuffle için yetmiyor
PYTHONPATH=src .venv/bin/python -m ghai.etl --input 'data/raw/*/*/*.json.gz' --output data/parquet --label full-342files
