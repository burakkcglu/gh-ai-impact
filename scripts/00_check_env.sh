#!/usr/bin/env bash
# Ortam bilgisini yazdırır, Spark smoke testini koşar, çıktıyı results/logs/ altına kaydeder.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
LOG=results/logs/00_check_env.log
MIN_DISK_GB=80
{
  echo "date:    $(date -u +%FT%TZ)"
  echo "python:  $($PY --version 2>&1)"
  echo "java:    $(java -version 2>&1 | head -1)"
  echo "pyspark: $($PY -c 'import pyspark; print(pyspark.__version__)')"
  echo "pandas:  $($PY -c 'import pandas; print(pandas.__version__)')"
  echo "pyarrow: $($PY -c 'import pyarrow; print(pyarrow.__version__)')"
  echo "cpu:     $(lscpu | sed -n 's/^Model name: *//p'), $(lscpu -p=CORE | grep -v '^#' | sort -u | wc -l) fiziksel / $(nproc) mantıksal çekirdek"
  echo "ram:     $(free -g | awk '/^Mem:/{print $2}') GiB"
  FREE=$(df -BG --output=avail . | tail -1 | tr -dc 0-9)
  echo "disk:    ${FREE} GB boş"
  [ "$FREE" -lt "$MIN_DISK_GB" ] && echo "UYARI: boş disk ${MIN_DISK_GB} GB'tan az"
  echo "--- spark smoke test ---"
  PYSPARK_PYTHON=$PY $PY - <<'PYEOF' 2>/dev/null
import time
from pyspark.sql import SparkSession, functions as F
s = SparkSession.builder.master("local[*]").appName("check_env").getOrCreate()
t = time.time(); n = s.range(10**7).count()
print(f"spark.range(10**7).count() = {n} ({time.time()-t:.1f} s)")
assert n == 10**7
df = s.range(5).withColumn("sq", F.col("id") * F.col("id")).toPandas()
print("toPandas:", df["sq"].tolist())
s.stop()
print("OK")
PYEOF
} | tee "$LOG"
