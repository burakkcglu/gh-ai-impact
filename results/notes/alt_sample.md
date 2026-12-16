# İkinci örnekleme kuralı: sonuçlar örnekleme gününe ve saatine duyarlı mı?

Kaynak: `tables/alt_sample_compare.csv` (ölçü × ay, iki örneklem, bootstrap %95 aralıkları),
`tables/alt_sample_summary.csv`, `logs/alt_sample.log`, `logs/alt_download.log`, `logs/etl_log.csv` (label alt_sample).
Kod: `ghai.alt_sample`; kural `configs/sampling.yaml` alt_sample.

## Tasarım
- Ana örneklem: her ayın 2. Çarşambası 12–17 UTC. İkinci kural: her ayın 4. Pazartesisi 0–5 UTC (Asya gündüzü,
  Amerika'da Pazar akşamı). Gün ve saat birlikte değişiyor; fark "kural farkı"dır, gün ve saat ayrıştırılamaz.
- 12 ay: 2021-06, 2022-01, 2022-06, 2022-10, 2023-06, 2024-01, 2024-06, 2024-10, 2025-03, 2025-06, 2025-08,
  2025-09. Aralık ayları tatil haftasına denk geldiği için (26.12.2022, 23.12.2024) yerine Ekim alındı.
- 72 dosya, 5,849.7 MB gz. Aynı ETL (Spark local[12], 110.5 s): 9,058,912 olay, 8,905,409 commit satırı.
- Aynı ölçüler ve aynı tanımlar (`ghai.aggregate`, `ghai.robustness`); repo düzeyinde bootstrap %95 aralıkları.

## Bulgular
| Ölçü | Spearman (12 ay) | Ana: ilk → son ay | İkinci: ilk → son ay | Aralığı çakışmayan ay |
|---|---|---|---|---|
| AI imzalı commit payı (%) | 0.97 | 0 → 0.587 | 0 → 0.638 | 1 / 12 |
| Trailer veya yazar adı (%) | 0.97 | 0 → 1.247 | 0 → 1.142 | – |
| Ajan PR payı (%) | 0.98 | 0 → 6.67 | 0 → 6.10 | 2 / 12 |
| AI review payı (%) | 0.90 | 0.02 → 16.5 | 0.08 → 22.7 | 8 / 12 |
| İnsan PR'ı merge oranı (%) | 0.80 | 84.8 → 82.4 | 82.0 → 76.4 | 10 / 12 |
| Otomasyon push payı (%) | 0.95 | 6.7 → 28.0 | 11.6 → 32.5 | – |
| İnsan PR'ı medyan boyut (satır) | 0.72 | 43 → 52 | 45 → 58 | – |
| İnsan PR'ı medyan açık kalma (saat) | 0.93 | 0.50 → 0.095 | 0.071 → 0.034 | – |

(İlk ay 2021-06, son ay 2025-09. AI ölçülerinde 2024 öncesi değerler sıfır olduğundan Spearman bağlarla şişiyor.)

- **AI benimseme ölçüleri kurala duyarlı değil.** Eylül 2025: AI imzalı commit 0.587% (0.541–0.631) ve 0.638%;
  ajan PR payı 6.67% (6.14–7.21) ve 6.10%. Ağustos 2025'te iki ölçünün aralıkları da çakışıyor.
- İstisna Haziran 2025: örneklem günleri 12 gün arayla (11 ve 23 Haziran) ve seri o ay hızla değişiyor
  (AI imzalı commit 0.207% → 0.363%, ajan PR payı 8.11% → 5.04%). Hızlı değişen aylarda tek günlük örneklem
  ayın tamamını temsil etmeyebilir.
- **Bazı ölçülerin düzeyi kurala bağlı, yönü değil:**
  - Otomasyon push payı ikinci kuralda her ay daha yüksek (medyan +5.4 puan): gece saatlerinde insan aktivitesi az.
  - AI review payı ikinci kuralda daha yüksek (Eylül 2025: 16.5% ve 22.7%).
  - İnsan PR'ı merge oranı ikinci kuralda her ay daha düşük (medyan −4.6 puan). İki kuralda da düşüyor, ama
    büyüklüğü farklı: −2.5 puan ve −5.6 puan (2021-06 → 2025-09).
- **Medyan açık kalma süresi pencereye çok bağlı** (2021-06: 0.50 ve 0.071 saat). Bu ölçü 6 saatlik pencerede kapanan
  PR'ları gördüğü için düzeyi raporlanmamalı.
- Ajan PR'larının merge oranı Haziran–Eylül 2025'te iki kuralda aynı: 93.3/92.2, 91.6/89.5, 89.3/89.9.

## Sonuç (rapor için)
- AI benimseme payları (commit imzası, ajan PR'ı) örnekleme kuralından bağımsız denebilir.
- Merge oranı, otomasyon payı ve AI review payının **düzeyi** örnekleme saatine bağlı; raporda bu ölçüler zaman
  içindeki değişim olarak ve "Çarşamba 12–17 UTC penceresinde" diye verilmeli. Değişimin yönü iki kuralda aynı.
- Açık kalma süresi raporda kullanılmamalı (ya da yalnız pencere içi ölçü olarak, düzey yorumu olmadan).
