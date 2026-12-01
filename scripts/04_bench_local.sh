#!/usr/bin/env bash
# Local Spark deneyleri. Sonuçlar results/bench/*.csv. Her ayar 3 koşu, medyan.
set -euo pipefail
cd "$(dirname "$0")/.."
export SPARK_LOCAL_DIRS="$PWD/data/spark-tmp"  # /tmp kotası shuffle için yetmiyor
export PYTHONPATH=src
for e in partitions shuffle caching cores python; do .venv/bin/python -m ghai.bench $e; done
