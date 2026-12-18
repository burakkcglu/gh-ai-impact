# Yerel makinede çekirdek × veri boyutu

Kaynak: `bench/cores_scale.csv`, `bench/etl_scale.csv`, `logs/bench_cores.log`, figür `figures/fig_cores.pdf`.
Kod: `ghai.bench cores_scale`, `ghai.bench etl`; koşu `scripts/05_bench_cores.sh` (17 Aralık 22:41 – 18 Aralık 06:27).

## Kurulum
- Makine: Intel i5-10500H (6 çekirdek, 12 thread), 16.1 GB RAM, Spark 4.1.4 yerel mod (`local[n]`). Koşu sırasında
  makinede başka iş yoktu.
- Her konfigürasyon 3 kez, medyan raporlanır. En küçük veri boyutunda Spark için bir ısınma koşusu atılır, süreye girmez.
- Veri boyutları: 1 ay (Haziran 2024), 6 ay (Ocak–Haziran 2024), 12 ay (2024) ve tüm örneklem (57 ay, 342 dosya, 36.37 GB gz).
- İki iş: (1) özet işi (`scale` ile aynı: olay sayıları, merge, commit, en büyük 100 repo), (2) JSON.gz → Parquet
  (ETL'in events tablosu, year/month bölümlü). Pandas aynı işi dosya dosya, tek süreçte yapar.
- Sonuçlar her boyutta motorlar ve thread sayıları arasında aynı (olay, PR, merge, commit sayıları, en büyük repo).
  Parquet çıktısının boyutu Spark ile Pandas arasında 0.1 MB'a kadar farklı (sıkıştırma), içerik aynı.

## Özet işi (medyan saniye)
| Veri | GB | Spark 1 | Spark 2 | Spark 4 | Spark 8 | Pandas |
|---|---|---|---|---|---|---|
| 1 ay | 0.74 | 28.6 | 15.2 | 10.5 | 6.8 | 45.6 |
| 6 ay | 4.46 | 171.3 | 91.3 | 52.2 | 40.9 | 281.3 |
| 12 ay | 9.07 | 316.6 | 177.2 | 93.1 | 68.1 | 519.1 |
| 57 ay | 36.37 | 1276.8 | 716.7 | 380.8 | 274.4 | 2218.2 |

## JSON.gz → Parquet (medyan saniye)
| Veri | GB | Spark 1 | Spark 2 | Spark 4 | Spark 8 | Pandas |
|---|---|---|---|---|---|---|
| 1 ay | 0.74 | 34.4 | 18.4 | 12.9 | 8.8 | 60.2 |
| 6 ay | 4.46 | 212.6 | 108.6 | 63.3 | 48.3 | 371.1 |
| 12 ay | 9.07 | 421.4 | 199.3 | 113.4 | 84.0 | 665.7 |

## Gözlemler
- Süre veri boyutuyla doğrusal artıyor. Spark 8 thread özet işinde 0.11–0.13 GB/sn okuyor, Pandas 0.016 GB/sn.
- 1 → 8 thread hızlanma: özet işinde 4.2–4.65×, ETL'de 3.9–5.0×. Büyük veride hızlanma biraz daha yüksek (57 ay
  4.65×, 1 ay 4.21×): küçük veride sabit maliyetler (oturum, planlama) payı büyük.
- 4 → 8 thread az kazandırıyor (57 ay: 380.8 → 274.4 sn, 1.39×). Makinenin 6 fiziksel çekirdeği var; 8 thread
  hyper-threading'e taşıyor.
- Spark 1 thread bile Pandas'tan hızlı: özet işinde 1.59–1.74×, ETL'de 1.58–1.75×. Spark 8 thread Pandas'tan 6.7–8.1×
  (özet), 6.8–7.9× (ETL) hızlı.
- Parquet'e yazmak özet işinden %12–33 daha uzun sürüyor.
- Tepe bellek: Pandas 57 ayda 9.18 GB, Spark 8 thread 5.97 GB. Pandas'ın belleği veriyle büyüyor (1 ay 3.64 GB), Spark'ınki
  daha yavaş (1 ay 3.43 GB, 8 thread).
- Koşular arası fark küçük: 35 satırın 27'sinde min–maks medyanın %5'inden az. En geniş: Spark 1 thread 57 ay
  (%13), Spark 2 thread ETL 12 ay ve Spark 8 thread ETL 1 ay (%10).

## Sınırlar
- Tek makine; gzip dosyası bölünemediği için her dosya tek task. 57 ayda 342 dosya, 8 thread için yeterli paralellik var.
- 12 thread (tüm mantıksal çekirdekler) bu deneyde yok; eski `scale.csv` 12 thread'i 1/6/12 ay için içeriyor.
- Cluster karşılaştırması (worker sayısı, makine tipi) ayrı: `bench/cluster_scale.csv`, `figures/fig_cluster.pdf`.
