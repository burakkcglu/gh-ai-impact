#!/usr/bin/env bash
# Proposal'daki çekirdek x veri boyutu deneyleri (özet işi ve JSON.gz -> Parquet). Makine boşken koşulmalı; saatler sürer.
# Biten satırlar atlanır: yarıda kalırsa aynı komutla devam eder.
set -euo pipefail
cd "$(dirname "$0")/.."
export SPARK_LOCAL_DIRS="$PWD/data/spark-tmp"  # /tmp kotası shuffle için yetmiyor
export PYTHONPATH=src
.venv/bin/python -m ghai.bench cores_scale --sizes 1,6,12,full
.venv/bin/python -m ghai.bench etl --sizes 1,6,12
