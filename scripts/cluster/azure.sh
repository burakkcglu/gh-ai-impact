#!/usr/bin/env bash
# Azure üzerinde Spark standalone cluster (1 master + worker VM'ler). Ayarlar: configs/azure_cluster.yaml
#   base                 resource group, ağ, master VM            (ücret başlar)
#   prep                 master: kod, 2024 ham veri, ETL, Spark master, iç ağdan veri sunucusu
#   workers <config>     worker VM'leri aç, veriyi master'dan çek, Spark worker başlat
#   run <config> [n]     master'da ghai.cluster_bench (n: kullanılacak worker sayısı)
#   stop_worker <i>      w<i> üzerindeki Spark worker sürecini durdur (VM açık kalır)
#   del_workers <config> worker VM'lerini ve IP'lerini sil
#   down                 sonuçları al, resource group'u tamamen sil  (ücret biter)
# Her açılış/kapanış results/bench/cluster_log.csv'ye yazılır (ghai.cluster_log).
set -euo pipefail
cd "$(dirname "$0")/../.."
AZ=${AZ:-$HOME/.local/bin/az}
# AZ_SUB: abonelik adı veya id (boşsa CLI'nin varsayılan aboneliği)
ACCT=(); [ -z "${AZ_SUB:-}" ] || ACCT=(--subscription "$AZ_SUB")
az_() { "$AZ" "$@" "${ACCT[@]}"; }
PY=.venv/bin/python
export PYTHONPATH=src
mkdir -p data/cluster results/logs
RG=ghai-bench
LOC=belgiumcentral
KEY=$HOME/.ssh/ghai_azure
MIP=10.10.1.4
REMOTE=/opt/ghai/repo
VPY=/opt/ghai/venv/bin
SSHO=(-i "$KEY" -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=data/cluster/known_hosts -o ConnectTimeout=20 -o ServerAliveInterval=30)

cfg() {  # cfg <config> <alan>
  $PY -c "import yaml,sys; c={x['name']:x for x in yaml.safe_load(open('configs/azure_cluster.yaml'))['configs']}; print(c[sys.argv[1]][sys.argv[2]])" "$1" "$2"
}
ip_of() { az_ vm show -d -g $RG -n "$1" --query publicIps -o tsv; }
rsh() { local h=$1; shift; ssh "${SSHO[@]}" ghai@"$(ip_of "$h")" "$@"; }

mkvm() {  # mkvm <ad> <boyut> <özel IP> <disk sku> <disk GB>
  az_ vm create -g $RG -n "$1" -l $LOC --image Ubuntu2404 --size "$2" --vnet-name ghai-vnet --subnet s1 \
    --private-ip-address "$3" --nsg "" --public-ip-sku Standard --admin-username ghai --ssh-key-values "$KEY.pub" \
    --storage-sku "$4" --os-disk-size-gb "$5" --custom-data scripts/cluster/cloud-init.sh \
    --nic-delete-option Delete --os-disk-delete-option Delete -o none
}

wait_ready() {  # cloud-init bitene kadar bekle (en fazla ~15 dk)
  # Azure aynı public IP'yi yeni VM'e verebilir: eski host anahtarı kalırsa ssh reddeder
  ssh-keygen -f data/cluster/known_hosts -R "$(ip_of "$1")" >/dev/null 2>&1 || true
  for _ in $(seq 90); do
    if rsh "$1" test -f /opt/ghai/READY 2>/dev/null; then echo "$1 hazır"; return 0; fi
    sleep 10
  done
  echo "$1 hazır olmadı" >&2; return 1
}

base() {
  [ -f "$KEY" ] || ssh-keygen -t ed25519 -N "" -f "$KEY" -C ghai-azure -q
  local me; me=$(curl -s https://api.ipify.org)
  az_ group create -n $RG -l $LOC -o none
  az_ network nsg create -g $RG -n ghai-nsg -o none
  az_ network nsg rule create -g $RG --nsg-name ghai-nsg -n ssh-me --priority 100 --protocol Tcp \
    --source-address-prefixes "$me/32" --destination-port-ranges 22 --access Allow -o none
  az_ network vnet create -g $RG -n ghai-vnet --address-prefix 10.10.0.0/16 --subnet-name s1 \
    --subnet-prefix 10.10.1.0/24 --network-security-group ghai-nsg -o none
  $PY -m ghai.cluster_log start master Standard_D2_v4 disk_StandardSSD_LRS_64 public_ip_standard
  mkvm master Standard_D2_v4 $MIP StandardSSD_LRS 64
  wait_ready master
}

prep() {
  tar c src configs | rsh master "tar x -C $REMOTE"
  # önceki koşuların CSV'leri: cluster_bench bunlara ekler, fetch yereldekini silmez
  tar c results/bench/cluster_scale.csv results/bench/cluster_shuffle.csv | rsh master "tar x -C $REMOTE"
  # 2024 örneklemi: dosya adı ve boyutu yereldeki kopyadan; master gharchive.org'dan indirir, boyut kontrolü yapar
  find data/raw/2024 -name '*.json.gz' -printf '%P %s\n' | sort > data/cluster/raw2024.txt
  rsh master "cat > $REMOTE/data/raw2024.txt" < data/cluster/raw2024.txt
  rsh master bash -s <<EOF
set -euo pipefail
cd $REMOTE/data
t0=\$(date +%s)
cut -d' ' -f1 raw2024.txt | xargs -P 6 -I{} sh -c 'f={}; mkdir -p raw/2024/\$(dirname \$f); [ -f raw/2024/\$f ] || curl -sfL --retry 4 -o raw/2024/\$f https://data.gharchive.org/\$(basename \$f)'
while read f s; do [ "\$(stat -c %s raw/2024/\$f)" = "\$s" ] || { echo "boyut farklı: \$f"; exit 1; }; done < raw2024.txt
echo "indirme: \$(( \$(date +%s) - t0 )) s, \$(wc -l < raw2024.txt) dosya, boyutlar yereldekiyle aynı"
cd $REMOTE
t0=\$(date +%s)
PYTHONPATH=src SPARK_LOCAL_DIRS=/opt/ghai/spark-tmp $VPY/python - <<'PYEOF'
import glob
from ghai.etl import run, spark_session
from ghai.sampling import load_config, ROOT
spark = spark_session("local[2]", memory="5g")
paths = sorted(glob.glob(str(ROOT / "data/raw/2024/*/*.json.gz")))
print(run(spark, paths, ROOT / "data/parquet", load_config()["push_commit_cap"]))
spark.stop()
PYEOF
echo "ETL (local[2]): \$(( \$(date +%s) - t0 )) s"
cd data && find raw/2024 parquet/commits -type f > manifest.txt
SPARK_HOME=/opt/ghai/spark setsid nohup /opt/ghai/spark/bin/spark-class org.apache.spark.deploy.master.Master --host $MIP --port 7077 --webui-port 8080 \
  > /opt/ghai/master.log 2>&1 < /dev/null &
setsid nohup $VPY/python -m http.server 8000 --bind $MIP --directory $REMOTE/data > /dev/null 2>&1 < /dev/null &
sleep 5; grep -m1 "Starting Spark master" /opt/ghai/master.log
EOF
}

workers() {
  local c=$1 size n cores mem res=()
  size=$(cfg "$c" size); n=$(cfg "$c" workers); cores=$(cfg "$c" cores); mem=$(cfg "$c" worker_mem)
  for i in $(seq "$n"); do res+=("$size" disk_Premium_LRS_128 public_ip_standard); done
  $PY -m ghai.cluster_log start "workers_$c" "${res[@]}"
  for i in $(seq "$n"); do mkvm "w$i" "$size" "10.10.1.1$i" Premium_LRS 128 & done
  wait
  for i in $(seq "$n"); do setup_worker "$i" "$cores" "$mem"; done
}

setup_worker() {  # setup_worker <i> <cores> <mem>: veriyi master'dan çek, Spark worker'ı başlat, kaydı bekle (<=60 s)
  local i=$1 cores=$2 mem=$3
  wait_ready "w$i"
  rsh "w$i" bash -s <<EOF
set -euo pipefail
cd $REMOTE/data
t0=\$(date +%s)
curl -sf http://$MIP:8000/manifest.txt -o manifest.txt
xargs -P 8 -I{} curl -sf --create-dirs -o {} http://$MIP:8000/{} < manifest.txt
echo "w$i veri: \$(wc -l < manifest.txt) dosya, \$(du -sh . | cut -f1), \$(( \$(date +%s) - t0 )) s"
SPARK_HOME=/opt/ghai/spark SPARK_LOCAL_DIRS=/opt/ghai/spark-tmp setsid nohup /opt/ghai/spark/bin/spark-class org.apache.spark.deploy.worker.Worker \
  spark://$MIP:7077 --cores $cores --memory $mem --host 10.10.1.1$i > /opt/ghai/worker.log 2>&1 < /dev/null &
for _ in \$(seq 30); do grep -m1 -E "Successfully registered|Failed" /opt/ghai/worker.log && exit 0; sleep 2; done
echo "w$i worker kaydı 60 s içinde görülmedi"; exit 1
EOF
}

run() {
  local c=$1 n=${2:-}
  [ -n "$n" ] || n=$(cfg "$c" workers)
  rsh master "cd $REMOTE && PYTHONPATH=src $VPY/python -m ghai.cluster_bench --master spark://$MIP:7077 \
    --config $c --vm $(cfg "$c" size) --workers $n --cores $(cfg "$c" cores) --exec-mem $(cfg "$c" exec_mem) 2>>/opt/ghai/bench_$c.err" \
    | tee -a "results/logs/cluster_$c.log"
  fetch
}

fetch() {
  local ip; ip=$(ip_of master)
  for f in cluster_scale cluster_shuffle; do
    scp "${SSHO[@]}" -q ghai@"$ip":$REMOTE/results/bench/$f.csv data/cluster/$f.remote.csv 2>/dev/null || continue
    if [ "$(wc -l < data/cluster/$f.remote.csv)" -ge "$(wc -l < results/bench/$f.csv)" ]; then
      cp data/cluster/$f.remote.csv results/bench/$f.csv
    else echo "fetch: master'daki $f.csv yereldekinden kısa, yazılmadı" >&2; fi
  done
}

stop_worker() { rsh "w$1" "pkill -f [d]eploy.worker.Worker || true"; }

del_workers() {
  local c=$1 n; n=$(cfg "$c" workers)
  for i in $(seq "$n"); do az_ vm delete -g $RG -n "w$i" --yes -o none & done
  wait
  for i in $(seq "$n"); do az_ network public-ip delete -g $RG -n "w${i}PublicIP" -o none || true; done
  $PY -m ghai.cluster_log end "workers_$c"
}

down() {
  fetch || true
  az_ group delete -n $RG --yes
  $PY -m ghai.cluster_log end master --note "resource group silindi"
  echo "group exists: $(az_ group exists -n $RG)"
}

"$@"
