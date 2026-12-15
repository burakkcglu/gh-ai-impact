# AI kod inceleme botları (Ocak 2021 – Kasım 2026)

## Kaynak ve yöntem
- Aynı GH Archive örneklemi: 342 saatlik dosya, her ayın 2. Çarşambası 12–17 UTC. ETL bu olay tiplerini tutmadığı için `ghai.review_bots extract` ham dosyalardan ayrıca çıkarıyor. Spark local[12]: 342 dosya, 5,803,926 satır, 177 s (`logs/review_extract.log`).
- Olaylar: PullRequestReviewEvent, PullRequestReviewCommentEvent; ayrıca PR üzerindeki IssueCommentEvent (ayrı sütun).
- **AI review:** review ya da review-comment olayı, hesap `configs/review_bots.yaml` listesinde. Liste, review olaylarında görülen bot hesaplarından (`tables/review_actors.csv`) elle seçildi. Dışarıda bırakılanlar dosyada yazıyor: kodlama ajanları, kural tabanlı analiz araçları, graphite-app, test/staging uygulamaları.
- "Copilot" login'i hem Copilot code review hem coding agent için kullanılıyor. Bu yüzden yorum olayları (IssueCommentEvent) AI review sayılmıyor. Copilot reviewer 2024-11 – 2025-03 arası `copilot-pull-request-reviewer[bot]`, 2025-04'ten itibaren `Copilot` olarak görünüyor; ikisi aynı araç sayılıyor.
- **Pay:** ay içinde review alan farklı PR'lar (repo + PR numarası) içinde en az bir AI review alanların oranı. Payda ve pay aynı 6 saatlik pencereden geliyor; 24 Mayıs 2025 veri kaybı payları değil sayıları etkiliyor.

## Tarihler (doğrulandı, 2026-12-16)
- Gemini Code Assist for GitHub, genel önizleme: **2025-02-25** (https://blog.google/innovation-and-ai/technology/developers-tools/gemini-code-assist-free/, yayın tarihi metadata ve sayfa).
- Copilot code review, tüm Copilot abonelerine genel önizleme: **2025-02-26** (https://github.blog/changelog/2025-02-26-code-review-in-github-copilot-is-now-in-public-preview/).

## Bulgular (`tables/review_share_monthly.csv`, `review_tool_share.csv`, `figures/fig_review_bots.pdf`)
| Ay | Review alan PR | AI review alan | Pay | AI'nın review olaylarındaki payı |
|---|---|---|---|---|
| 2022-11 | 22,463 | 6 | 0.03% | 0.22% |
| 2023-12 | 23,444 | 80 | 0.34% | 0.96% |
| 2024-06 | 24,360 | 291 | 1.20% | 1.47% |
| 2024-12 | 24,706 | 772 | 3.13% | 4.15% |
| 2025-02 | 25,551 | 876 | 3.43% | 4.31% |
| 2025-03 | 28,209 | 1,404 | 4.98% | 5.63% |
| 2025-04 | 27,499 | 2,114 | 7.69% | 8.88% |
| 2025-06 | 19,467 | 2,336 | 12.00% | 16.26% |
| 2025-09 | 19,622 | 3,234 | **16.48%** | **22.35%** |

- 2023 ortasına kadar pay %0.1'in altında. İlk sürekli artış CodeRabbit ile geliyor (2023-07'den itibaren görülüyor).
- Şubat 2025'teki iki önizlemeden sonra pay 3.4%'ten (Şubat) 7.7%'ye (Nisan) çıkıyor. Copilot reviewer'ın payı Mart'ta 1.14%, Nisan'da 4.16%.
- Eylül 2025'te araç başına pay (review alan PR'lar içinde): Copilot 6.73%, CodeRabbit 4.51%, Codex 2.06%, Gemini 1.75%. Codex review hesabı (`chatgpt-codex-connector[bot]`) örneklemde ilk kez Eylül 2025'te görülüyor.
- AI review olaylarının payı (22.35%) PR payından (16.48%) yüksek: AI botları PR başına insanlardan daha çok review ve satır yorumu yazıyor.

## Sınırlar
- 6 saatlik pencere: bir PR'ın tüm inceleme geçmişi görülmüyor. Pay, "o pencerede review alan PR'lar" içindir.
- Bot listesi elle seçildi; küçük AI review uygulamalarının bir kısmı listede olmayabilir. Bu yüzden pay alt sınırdır.
- Sourcery 2023'ten önce kural tabanlı bir refactoring aracıydı. 2021–2022'de ayda 3–9 PR ile pay üzerinde etkisi yok (≤0.13%).
- 2021-10: o günün dosyalarında olayların ~%25'i var (`full_coverage.csv`). Sayılar düşük, pay etkilenmez.
- Betimsel: AI review'un PR kalitesine ya da insan review'una etkisi burada ölçülmüyor.

## Uzatma: Ekim 2025 – Aralık 2026
### GH Archive (uzatma örneklemi)
- Aynı kural, 90 dosya, `data/raw_ext/` (2.3 GB; `configs/sampling.yaml` extension, `ghai.download --extension`). Çıkarma 432 dosya, 6,157,276 satır, 195 s.
- **GH Archive 2026'da PR ve review olaylarının çoğunu kaçırıyor** (`tables/ext_coverage.csv`). Aylık 6 dosyada PullRequestReviewEvent: Ekim 2025 26,603; Şubat 2026 12,446; Mart 2026 6,052; Temmuz 2026 394. Toplam olay Ağustos 2026'ya kadar ~0.9 milyon/ay, Kasım–Aralık 2026'da ~20 bin ve PushEvent yok. Bu yüzden GH Archive serisi **Şubat 2026'da kesiliyor**; sonraki aylar tabloda var ama yorumlanmıyor.

### GitHub Search API (`ghai.search_reviews`, `tables/search_review_bots.csv`)
- Ölçü: o ay açılan ve bugüne kadar en az bir review almış PR'lar (`-review:none`) içinde, listedeki botlardan biri tarafından review edilenler (`reviewed-by:app/<slug>`; aynı sorgudaki birden çok `reviewed-by` OR gibi çalışıyor: CodeRabbit 61,278 + Gemini 39,809 → 98,640, Eylül 2025). Bot uygulamaları `configs/review_bots.yaml` search_apps. Tüm sorgularda incomplete_results = false.
- GH Archive ile tutarlılık (Ocak 2024 – Şubat 2026, 26 ay): Pearson r = 0.998, Spearman 0.993. GH Archive değeri Search API'nin medyan 0.53 katı; 6 saatlik pencere bir PR'ın review'larının yalnız bir kısmını görüyor.

| Ay | Review alan PR | AI review alan | Review alanlar içinde | Tüm yeni PR'lar içinde | Review alan / tüm PR |
|---|---|---|---|---|---|
| 2024-01 | 789,726 | 7,409 | 0.94% | 0.17% | 18.2% |
| 2025-02 | 900,442 | 52,388 | 5.82% | 1.06% | 18.3% |
| 2025-04 | 947,015 | 157,720 | 16.65% | 2.88% | 17.3% |
| 2025-09 | 1,013,505 | 315,799 | 31.16% | 4.20% | 13.5% |
| 2026-02 | 1,157,716 | 735,131 | 63.50% | 7.46% | 11.8% |
| 2026-05 | 1,483,601 | 1,167,767 | **78.71%** | **8.56%** | 10.9% |
| 2026-11 | 3,023,842 | 2,056,509 | 68.01% | 5.50% | 8.1% |

- Review alan PR'ların çoğunda artık bir AI review var (Mayıs 2026'da %79). Ama tüm yeni PR'ların yalnız %5–9'u AI review alıyor: PR sayısı 2026'da çok arttı (Kasım 2026'da 37.4 milyon) ve PR'ların çoğu hiç review almıyor. Review alan PR'ların payı %18'den (2024) %8'e (Kasım 2026) düştü.
- Araç başına (review alan PR'lar içinde, Kasım 2026): Copilot 24.9%, CodeRabbit 19.7%, Codex 14.5%, Claude 3.9%, Cursor 2.4%, Gemini 0.8%. Copilot reviewer Mart 2025'te 3.4%, Nisan 2025'te 9.8%.
- Gemini'nin payı Temmuz 2026'da 6.8%, Ağustos 2026'da 0.98%. Bu düşüşün nedeni (uygulama değişikliği mi, kullanım mı) doğrulanmadı.

### Ek sınırlar
- "Review alan" PR'lara botların review'ları da dahil: yalnız bot review'u alan PR da payda sayılıyor. Search API'de "insan review'u almış" diye bir filtre yok.
- Son aylar sağdan sansürlü: Kasım 2026'da açılan PR'ların review'larının bir kısmı henüz gelmedi.
