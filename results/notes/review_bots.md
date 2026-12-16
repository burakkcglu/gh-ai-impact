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
- Sorgular: o ay açılan tüm PR'lar; en az bir "karar" review'u alanlar (`-review:none`); listedeki botlardan biri tarafından review edilenler (`reviewed-by:app/<slug>`; aynı sorgudaki birden çok `reviewed-by` OR gibi çalışıyor: CodeRabbit 61,278 + Gemini 39,809 → 98,640, Eylül 2025). Bot uygulamaları `configs/review_bots.yaml` search_apps. Tüm sorgularda incomplete_results = false.
- **Düzeltme (16 Aralık 2026):** `-review:none` yalnız onay veya değişiklik isteği içeren review'ları sayıyor; yalnız yorum bırakan review "none" sayılıyor. Eylül 2025: `review:approved` 874,850 + `review:changes_requested` 24,784; `-review:none` 1,013,340. AI botlarının review'larının 96.4%'ü "commented" (GH Archive, Haziran–Eylül 2025; diğer hesaplarda 45.8%) ve 6 saatlik pencerede AI review alan PR'ların 87%'sinde (8,463 / 9,734) karar review'u yok. Bu yüzden AI review alan PR'lar `-review:none` kümesinin alt kümesi değil. Doğrudan kontrol (`logs/search_review_none_probe.log`, Eylül 2025): AI review alan PR'ların `review:none` olanları Codex 52,904 / 53,985, Copilot 101,162 / 143,393, CodeRabbit 37,158 / 61,279. Önceki sürümdeki "review alanlar içinde" payı (tablodaki `pct_of_reviewed`) bir pay değil, iki sayının bölümü; kullanılmamalı. Aşağıda AI review **tüm yeni PR'lar içinde** veriliyor.
- GH Archive ile tutarlılık (Ocak 2024 – Şubat 2026, 26 ay): Pearson r = 0.998, Spearman 0.993. Seviyeler karşılaştırılamaz: GH Archive'da payda o pencerede herhangi bir review alan PR'lar, Search API'de karar review'u alanlar; ayrıca 6 saatlik pencere bir PR'ın review'larının yalnız bir kısmını görüyor.

| Ay | Tüm yeni PR'lar | AI review alan | Tüm yeni PR'lar içinde | Karar review'u alan / tüm PR |
|---|---|---|---|---|
| 2024-01 | 4,336,014 | 7,409 | 0.17% | 18.2% |
| 2025-02 | 4,933,733 | 52,388 | 1.06% | 18.3% |
| 2025-04 | 5,472,165 | 157,720 | 2.88% | 17.3% |
| 2025-09 | 7,512,234 | 315,799 | 4.20% | 13.5% |
| 2026-02 | 9,850,496 | 735,131 | 7.46% | 11.8% |
| 2026-05 | 13,647,896 | 1,167,767 | **8.56%** | 10.9% |
| 2026-11 | 37,381,567 | 2,056,509 | 5.50% | 8.1% |

- Tüm yeni PR'ların 2024 başında 0.17%'si, Mayıs 2026'da 8.56%'sı bir AI review botundan review aldı; Kasım 2026'da 5.50%. PR sayısı 2026'da çok arttı ve PR'ların çoğu hiç review almıyor. Onay veya değişiklik isteği alan PR'ların payı 18%'den (2024) 8%'e (Kasım 2026) düştü.
- Araç başına AI review alan PR, Kasım 2026: Copilot 752,271; CodeRabbit 595,033; Codex 439,189; Greptile 123,040; Claude 117,528; Cursor 73,432; Sourcery 64,162; Gemini 24,489; Amazon Q 10,837 (`search_review_bots.csv`, `prs`).
- Gemini review alan PR'lar tüm yeni PR'lar içinde: Haziran 2026 1.16%, Temmuz 0.72%, Ağustos 0.094%. Bu düşüşün nedeni (uygulama değişikliği mi, kullanım mı) doğrulanmadı.

### Ek sınırlar
- Search API'de "insan review'u almış" diye bir filtre yok; karar review'u çoğunlukla insanlardan geliyor ama botları da içerebilir.
- Son aylar sağdan sansürlü: Kasım 2026'da açılan PR'ların review'larının bir kısmı henüz gelmedi.
