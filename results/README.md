# Sonuç dosyaları
Rapordaki her sayı bu klasördeki bir dosyadan gelir.

| Sayı / iddia | Dosya | Üreten |
|---|---|---|
| Makine ve yazılım sürümleri | `logs/00_check_env.log` | `scripts/00_check_env.sh` |
| Örnek dosya boyutu, olay sayısı (12 dosya) | `tables/data_sizes.csv` | `ghai.schema_check` |
| Alan doluluk oranları, Ekim 2025 kırpması | `tables/field_availability.csv` | `ghai.schema_check` |
| Olay tipi dağılımı | `tables/event_types.csv` | `ghai.schema_check` |
| PR action değerleri, closed+merged | `tables/pr_actions.csv` | `ghai.schema_check` |
| Dakika başına olay | `tables/minute_coverage.csv` | `ghai.schema_check` |
| Mayıs 2025 olay kaybı (14/21 Mayıs vs 28 Mayıs/11 Haz, 15 UTC) | `tables/event_loss.csv` | `ghai.anomaly_check` |
| Push boyutu aykırıları (üst sınır değişimi) | `tables/push_size_check.csv` | `ghai.anomaly_check` |
| CreateEvent ref_type dağılımı | `tables/create_ref_types.csv` | `ghai.anomaly_check` |
| PR olaylarında en aktif hesaplar | `tables/pr_top_actors.csv` | `ghai.anomaly_check` |
| Ajan dal öneki / hesap önizlemesi | `tables/agent_preview.csv` | `ghai.anomaly_check` |
| Örneklemin toplam boyutu (342 dosya, HEAD) | `tables/sample_sizes_head.csv` | `ghai.head_sizes` |
| ETL süre/boyut/satır | `logs/etl_log.csv` | `ghai.etl` |
| İndirme kaydı | `logs/download_log.csv` | `ghai.download` |
| ETL satır sayısı, null oranı, 20 satır kontrolü (12 örnek dosya) | `tables/etl_rowcount_check.csv`, `etl_null_rates.csv`, `etl_row_check.csv` | `ghai.etl_check` |
| Trailer ve yazar adı sinyali karşılaştırması (2025-09-10) | `tables/author_signal_preview.csv` | tek seferlik, `ai_author_tool` sütunu |
| Tam veri satır/null/kapsam, tekrar id | `tables/full_coverage.csv`, `full_null_rates.csv`, `logs/03_aggregate.log` | `ghai.full_check` |
| Placebo (Kasım 2022 öncesi işaretler) | `tables/signal_placebo.csv` | `ghai.full_check` |
| Aylık sayılar, oranlar, AI payları | `tables/monthly_counts.csv`, `monthly_ratios.csv`, `monthly_ai.csv` | `ghai.aggregate` |
| ±6 ay milestone karşılaştırması | `tables/milestone_before_after.csv` | `ghai.aggregate` |
| Rapordaki trend sayıları | `tables/report_numbers.csv` | `ghai.report_numbers` |
| Trend figürü | `figures/fig_trends.pdf` | `ghai.plots` |
| Spark deneyleri (12 ay / 2024, 1 ay / 2024-06) | `bench/*.csv` | `ghai.bench` |
| Raporda benchmark tablosu | `report/progress/bench_table.tex` | `ghai.bench_table` |
| Rapor alan tablosu | `report/progress/fields_table.tex` | `field_availability.csv`'den |
| Ekip üyesi etiketleri (25 satır, katmanlı) | `tables/label_short_summary.csv` | `ghai.label_summary` (etiketler `data/label_short.csv`, git dışı) |
| Yalnız ajan hesabına dayanan PR payı | `tables/agent_login_floor.csv` | `ghai.label_summary` |
| Ajan PR payı, 14/21/28 Mayıs 15 UTC | `tables/agent_preview.csv`, `pr_actions.csv` | `ghai.anomaly_check`, `ghai.schema_check` |
| Ablation: işaretli/işaretsiz commit mesaj üslubu (dönem, grup, araç) | `tables/ablation_style.csv` | `ghai.ablation` (ara veri `data/parquet/ablation_features`, git dışı) |
| Ablation: aylık mesaj üslubu | `tables/ablation_style_monthly.csv`, `figures/fig_ablation_style.pdf` | `ghai.ablation`, `ghai.plots` |
| Ablation senaryoları (a) alt sınır, (b) eşik sonrası "AI-exposed" | `tables/ablation_scenarios.csv` | `ghai.ablation` |
| Ajan PR'larının araç kırılımı (merge, süre, kendi kapatma) | `tables/ablation_pr_tools.csv` | `ghai.ablation` |
| Ablation koşu süresi | `logs/ablation.log` | `ghai.ablation` |
| İlk işaretli commit'ten önce/sonra aynı repo (ve hesap) içindeki işaretsiz commit'ler | `tables/ablation_repo_before_after.csv`, `logs/ablation_before_after.log` | `ghai.ablation --only before_after` |
| Diff örneği: commit başına dosya, satır, kategori, ajan dosyası ölçüleri | `tables/diff_sample_commits.csv` | `ghai.diff_sample` (ham API yanıtları `data/diff_sample/`, git dışı) |
| Diff örneği: grup ve araç özetleri, erişilemeyen commit oranları | `tables/diff_sample_summary.csv` | `ghai.diff_sample summarize` |
| Diff örneği: işaretli ve aynı repo/aydan işaretsiz eşleri, Wilson %95 aralığı | `tables/diff_sample_pairs.csv` | `ghai.diff_sample summarize` |
| Diff çekim süresi ve HTTP durumları | `logs/diff_fetch.log` | `ghai.diff_sample fetch` |
| Veri boyutu ölçeklemesi (1/6/12 ay, Spark 12/1 thread, Pandas): süre, olay/sn, tepe bellek, sonuç eşitliği | `bench/scale.csv`, `logs/bench_scale.log` | `ghai.bench scale` |
| Ağır shuffle (commit tablosu countDistinct): AQE x shuffle partitions | `bench/shuffle_heavy.csv`, `logs/bench_shuffle_heavy.log` | `ghai.bench shuffle_heavy` |
| Benchmark figürü | `figures/fig_bench.pdf` | `ghai.plots --only bench` |
