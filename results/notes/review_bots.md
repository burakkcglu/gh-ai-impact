# AI kod inceleme botları (Ocak 2021 – Eylül 2025)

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
- Ekim 2025 sonrası örneklemde yok. Olay tipi ve hesap adı payload kırpmasından etkilenmediği için seri, yeni dosyalar indirilerek bugüne uzatılabilir (ayda 6 dosya, Ekim 2025 – Kasım 2026 için ~10 GB).
- Betimsel: AI review'un PR kalitesine ya da insan review'una etkisi burada ölçülmüyor.
