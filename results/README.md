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
| Benchmark figürü (ölçek, bellek, shuffle/AQE, caching) | `figures/fig_bench.pdf`; veri `bench/scale.csv`, `shuffle_heavy.csv`, `caching.csv` | `ghai.plots --only bench` |
| Azure Spark standalone: worker sayısı, makine tipi (12 ay/2024), ağır shuffle | `bench/cluster_scale.csv`, `bench/cluster_shuffle.csv`, `logs/cluster_*.log`, `logs/azure_*.log` | `scripts/cluster/azure.sh`, `ghai.cluster_bench` |
| Cluster süresi ve tahmini maliyeti | `bench/cluster_log.csv` | `ghai.cluster_log` |
| GitHub Search API: sorgu kararlılığı, aylık ajan PR sayıları ve payları | `tables/search_api_probe.csv`, `search_agent_prs.csv`, `search_agent_share.csv`, `search_commit_windows.csv`, `notes/search_api_findings.md` | `ghai.search_probe`, `ghai.search_prs` |
| Search API ile GH Archive ajan PR payı karşılaştırması (Oca–Eyl 2025) | `tables/search_vs_gharchive.csv`, `search_vs_gharchive_summary.csv` | `ghai.search_validate` |
| Kontrol repoları: aylık commit, üslup, AI izi; işaretli commit listesi | `tables/control_monthly.csv`, `control_ai_commits.csv`, `notes/control_policies.md` | `ghai.control_repos` |
| AI trailer'ında adı geçen Claude modeli ve sürümü (aylık), ilk görülme ve çıkış tarihi | `tables/control_model_mentions.csv`, `control_model_firstseen.csv`, `notes/model_milestones.md` | `ghai.model_versions` (çıkış tarihleri `configs/model_releases.yaml`) |
| Opus sürüm payları figürü | `figures/fig_model_versions.pdf` | `ghai.plots --only models` |
| PR review/yorum olayları: bot hesapları listesi | `tables/review_actors.csv` | `ghai.review_bots actors` (ara veri `data/parquet/reviews`, git dışı) |
| AI review alan PR payı (aylık), araç kırılımı | `tables/review_share_monthly.csv`, `review_tool_share.csv`, `review_bots_monthly.csv`, `notes/review_bots.md` | `ghai.review_bots summarize` (liste `configs/review_bots.yaml`) |
| Review olayları çıkarma süresi | `logs/review_extract.log` | `ghai.review_bots extract` |
| AI review figürü | `figures/fig_review_bots.pdf` | `ghai.plots --only reviews` |
| Uzatma örneklemi (Ekim 2025 – Aralık 2026) dosya başına olay sayıları | `tables/ext_coverage.csv` | `src/ghai/ext_coverage.py` |
| Search API: AI review alan PR'lar (aylık, araç kırılımı), review alan ve tüm PR sayıları | `tables/search_review_bots.csv`, `logs/search_reviews.log`, `logs/search_review_none_probe.log` | `ghai.search_reviews` |
| Ajan talimat dosyaları: repo başına varlık ve ilk ekleme tarihi | `tables/agent_files_repos.csv`, `notes/agent_files.md` | `ghai.agent_files sample/meta/resolve/trees/dates/summarize` (ham yanıtlar `data/agent_files`, git dışı; loglar `logs/agent_files_*.log`) |
| Ajan talimat dosyaları: aylık kümülatif benimseme | `tables/agent_files_adoption.csv`, `figures/fig_agent_files.pdf` | `ghai.agent_files summarize`, `ghai.plots --only agentfiles` |
| Copilot düşüşü: ajan dal öneklerinden açılan PR'lar (aylık), Copilot hesabı ve kullanıcı hesabı | `tables/search_branch_prs.csv`, `logs/search_branches.log`, `notes/copilot_drop.md` | `ghai.search_branches` |
| Copilot düşüşü: GH Archive uzatmasında push ve PR dal önekleri | `tables/ext_branch_counts.csv` | `ghai.ext_branches data/raw_ext ...` |
| Copilot düşüşü: `head:copilot/` hesap kırılımı, commit araması denemesi | `logs/copilot_head_author.log`, `logs/copilot_commit_search.log` | `scripts/probes/copilot_*.py` |
| Copilot düşüşü figürü | `figures/fig_copilot_drop.pdf` | `ghai.plots --only copilot` |
| Yazan × inceleyen (review alan PR'lar, 2021 – Ekim 2025) | `tables/review_matrix.csv`, `review_matrix_agents.csv`, `notes/review_matrix.md` | `ghai.review_matrix` |
| Kontrol repoları: AI izli commit'lerin geri alınma oranı | `tables/control_reverts.csv`, `notes/control_reverts.md` | `ghai.control_reverts` |
| Kontrol repoları: AI izli commit'lerin saati ve günü | `tables/control_timing.csv`, `notes/control_timing.md` | `ghai.control_timing` |
| PR açanların repoyla ilişkisi (author_association) | `tables/newcomers_monthly.csv`, `logs/newcomers_extract.log`, `notes/newcomers.md` | `ghai.newcomers extract/summarize` |
| Dil kırılımı, commit granularity | `tables/pr_language_monthly.csv`, `pr_language_ai.csv`, `granularity_monthly.csv`, `notes/ecosystem.md` | `ghai.ecosystem language/granularity` |
| Sözcük parmak izi: kelime listesi, aylık pay (uzunluk grubu), aynı repolar | `tables/wordprint_lexicon.csv`, `wordprint_monthly.csv`, `wordprint_panel.csv`, `logs/wordprint_series.log`, `notes/wordprint.md` | `ghai.wordprint lexicon/series/panel` |
| AIDev-pop: ajan PR'larının merge oranı, süreleri, inceleme türü | `tables/aidev_outcomes.csv`, `aidev_review_mix.csv`, `logs/aidev_summary.log`, `logs/aidev_download.log`, `notes/aidev.md` | `ghai.aidev` (veri `data/aidev`, git dışı) |
| AIDev-pop: ajan PR'larına insan dokunuşu (commit yazarı, başka insan yorumu/review'u, Copilot yeniden çalıştırma) ve merge | `tables/aidev_human_touch.csv`, `aidev_human_touch_merge.csv`, `logs/aidev_touch.log`, `notes/aidev.md` | `ghai.aidev_touch` (veri `data/aidev`, git dışı) |
| AI araçlarının aynı repoda birlikte kullanımı (talimat dosyaları; GH Archive trailer/dal/hesap, Haz–Eyl 2025) | `tables/agent_files_cooccurrence.csv`, `agent_files_combos.csv`, `agent_files_order.csv`, `trailer_couse.csv`, `logs/tool_couse_files.log`, `logs/tool_couse_trailers.log`, `notes/agent_files.md` | `ghai.tool_couse files/trailers` |
| GitHub Innovation Graph: çeyreklik push/geliştirici/repo; GH Archive push/saat ve Search API PR ile endeks karşılaştırması | `tables/innovation_graph.csv`, `figures/fig_innovation_graph.pdf`, `logs/innovation_graph.log`, `notes/innovation_graph.md` | `ghai.innovation_graph` (veri `data/innovation_graph`, git dışı) |
| 2026 PR patlamasının bileşimi: aylık PR'lar dal öneki, otomasyon botu, durum ve repo diline göre (Ocak 2025 – Kasım 2026) | `tables/search_pr_composition.csv`, `logs/search_pr_composition.log`, `notes/pr_explosion.md` | `ghai.search_pr_composition` |
| PR büyümesinin bileşenlere dağılımı (dönem farkları, `share_of_growth_pct`) | `tables/search_pr_growth.csv`, `notes/pr_explosion.md` | `ghai.search_pr_composition summary` |
| Figür: PR bileşimi (dal/hesap, durum, dil) | `figures/fig_pr_composition.pdf` | `ghai.search_pr_composition summary` |
| PR örneklemi: bot payı, author_association, repo/hesap yaşı, merge hızı, gövdede AI izi (6 ay, ay başına ~2,300 PR) | `tables/search_pr_sample.csv`, `logs/search_pr_sample.log`, `notes/pr_explosion.md` | `ghai.search_pr_sample` (ham veri `data/search_pr_sample/`, git dışı) |
| `head:main` / `head:master` 1 Ekim 2026 kırılması kontrol sorguları | `logs/search_head_master_check.log`, `notes/pr_explosion.md` | elle, `ghai.search_probe.get` |
| Ajan dalı payı dile göre (2025 Q3 – 2026 Q4) | `tables/search_agent_language.csv`, `logs/search_agent_language.log`, `notes/ecosystem.md` | `ghai.search_agent_language` |
| Repo düzeyinde bootstrap %95 aralıkları (AI imzalı commit, ajan PR, merge oranları, AI review) | `tables/bootstrap_ci.csv`, `notes/robustness.md` | `ghai.robustness extract/ci` (ara veri `data/parquet/repo_month`, git dışı) |
| Placebo milestone'lar (±6 ay farkının her ay için dağılımı) | `tables/placebo_milestones.csv`, `notes/robustness.md` | `ghai.robustness placebo` |
| Azure cluster figürü (worker ölçeklemesi, makine tipleri) | `figures/fig_cluster.pdf` | `ghai.plots --only bench` (veri `bench/cluster_scale.csv`) |
| Search API: yazan grubu (dal öneki) × inceleme, 2025–2026 | `tables/search_review_matrix.csv`, `logs/search_review_matrix.log`, `notes/review_matrix.md` | `ghai.search_review_matrix` |
| Olay kaybı: id kapsaması, tip başına Search API oranı, tip payları | `tables/event_capture_hourly.csv`, `event_loss_monthly.csv`, `search_monthly_totals.csv`, `logs/event_loss_ids.log`, `logs/event_loss_search.log`, `notes/event_loss.md` | `ghai.event_loss ids/search/summary` |
| AI imza regex recall (AIDev ajan commit'leri, GH Archive ajan dalları) | `tables/recall_aidev.csv`, `recall_gharchive.csv`, `recall_author_names.csv`, `notes/recall.md` | `ghai.recall` |
| İkinci örnekleme kuralı (4. Pazartesi 0–5 UTC, 12 ay): ölçü karşılaştırması ve eğilim uyumu | `tables/alt_sample_compare.csv`, `alt_sample_summary.csv`, `logs/alt_sample.log`, `logs/alt_download.log`, `logs/etl_log.csv`, `notes/alt_sample.md` | `ghai.download --alt`, `ghai.alt_sample etl/reviews/repomonth/compare/summary` (veri `data/raw_alt`, `data/parquet_alt`, git dışı) |
| Script hesapları: eşik bazında aylık sayılar, AI payları, ±6 ay ve placebo, zirve aylarındaki en büyük hesaplar | `tables/script_monthly.csv`, `script_ai_share.csv`, `script_milestones.csv`, `script_peaks.csv`, `logs/script_accounts.log`, `notes/script_accounts.md` | `ghai.script_accounts` |
| Revert payı, issue sayıları, script'siz merge oranı ve PR boyutu | `tables/monthly_reverts.csv`, `monthly_issues.csv`, `monthly_merge_filtered.csv`, `logs/extra_metrics.log`, `notes/extra_metrics.md` | `ghai.extra_metrics` |
| Figür: merge oranı, PR boyutu, revert payı | `figures/fig_pr_metrics.pdf` | `ghai.plots --only trends` |
| Kontrol repoları: commit başına değişen satır (yarıyıl), AI izli ve izsiz | `tables/control_edits_halfyear.csv`, `control_edits_ai.csv`, `logs/control_edits_*.log`, `notes/control_edits.md` | `ghai.control_edits` (ham veri `data/control_edits`, git dışı) |
| Ekip etiketlemesi: örnek ve Excel dosyaları | `data/labels` (git dışı) | `ghai.label_sheet make` |
| Ekip etiketleri (149 satır, 3 kişi): kural türü ve araç başına AI oranı, ağırlıklı oran, etiketçi uyumu | `tables/label_team_precision.csv`, `tables/label_team_agreement.csv`, `notes/labels.md` | `ghai.label_sheet score` |
| Kontrol repoları PR/MR: Wine (GitLab, tüm MR'lar), Gentoo, FreeBSD, LLVM, nixpkgs (çeyreklik sayı, merge, Claude Code imzası, örnek PR boyutu) | `tables/control_prs_quarterly.csv`, `logs/control_prs.log`, `logs/control_prs_summary.log`, `notes/control_prs.md` | `ghai.control_prs wine/github/summarize` (ham veri `data/control_prs`, git dışı) |
| Dal önekine göre PR gövdesinde Claude Code imzası (2025-01 – 2026-11) | `tables/search_branch_body.csv`, `logs/search_branch_body.log`, `notes/pr_explosion.md` | `ghai.search_branch_body` |
| Çekirdek x veri boyutu (1/2/4/8 thread, 1/6/12/57 ay, Pandas): özet işi ve JSON.gz -> Parquet | `bench/cores_scale.csv`, `bench/etl_scale.csv`, `logs/bench_cores.log`, `notes/bench_cores.md` | `scripts/05_bench_cores.sh` |
| Figür: çekirdek x veri boyutu (süre, hızlanma) | `figures/fig_cores.pdf` | `ghai.plots --only bench` |
