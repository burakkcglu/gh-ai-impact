#!/bin/bash
# Runs once on first boot of every VM (az vm create --custom-data). Java 17 + the same PySpark version.
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q openjdk-17-jre-headless python3-venv
python3 -m venv /opt/ghai/venv
/opt/ghai/venv/bin/pip install -q pyspark==4.1.4 psutil pyyaml requests pyarrow
ln -s "$(/opt/ghai/venv/bin/python -c 'import os,pyspark;print(os.path.dirname(pyspark.__file__))')" /opt/ghai/spark
mkdir -p /opt/ghai/repo/data /opt/ghai/spark-tmp
chown -R ghai:ghai /opt/ghai
touch /opt/ghai/READY
