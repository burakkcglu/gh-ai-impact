# AIDev: ajan PR'larının sonucu ve incelenmesi (100+ yıldızlı repolar)

Kaynak: `tables/aidev_outcomes.csv` (ajan × çeyrek), `tables/aidev_review_mix.csv`, `logs/aidev_summary.log`.
Kod: `ghai.aidev`. Veri: AIDev v5 (hao-li/AIDev, Hugging Face, CC BY 4.0), revizyon b8dc67df…, AIDev-pop tabloları
`pull_request`, `pr_reviews`, `pr_timeline`, `repository` (1.6 GB, `data/aidev`, git dışı; `logs/aidev_download.log`).

## AIDev hakkında (README'den, 2026-12-16)
- v5: 7,685,281 ajan PR'ı, 961,168 repo, kesim 2026-03-31. AIDev-pop: 100+ yıldızlı repolar (361,296 PR).
- Ajan PR'ları GitHub Search API ile toplanmış (`head:codex/`, `head:copilot/`, `head:cursor/`, Claude imzaları,
  Jules ve Devin hesapları). Aylık sayıları bizim Search API serilerinden bağımsız değil; burada kullanılmadı.
- AIDev-pop'ta Copilot PR'ı yalnız yazarı `Copilot` hesabıysa sayılıyor.
- README: Jules PR'ları Ocak 2026 sonundan itibaren ~15 kat düşmüş ve bu canlı API ile doğrulanmış gerçek bir
  değişiklik. Bizim Search API serimizde de Jules Ocak 2026'da 97,810, Şubat'ta 4,803 (`search_agent_share.csv`).

## Yöntem
- Şubat 2026 sonuna kadar açılan PR'lar (262,166); her PR için açılıştan sonraki 30 gün (merge, review).
- İnceleyen: insan (PR'ın yazarı olmayan kullanıcı), AI review botu (`configs/review_bots.yaml`), ajanın kendi
  hesabı (sayılmaz). Yalnız resmî review kayıtları; PR yorumları sayılmıyor.

## Bulgular
| Ajan | PR | 30 günde merge | Medyan merge süresi | Review yok | Yalnız insan | Yalnız AI | İnsan ve AI |
|---|---|---|---|---|---|---|---|
| Codex | 49,547 | 78.9% | 0.04 saat | 81.5% | 3.9% | 12.5% | 2.2% |
| Claude Code | 107,161 | 72.6% | 0.90 saat | 59.6% | 16.2% | 17.9% | 6.4% |
| Copilot | 81,629 | 57.9% | 2.69 saat | 50.9% | 28.6% | 6.7% | 13.9% |
| Devin | 10,279 | 59.2% | 1.60 saat | 54.5% | 34.7% | 4.7% | 6.1% |
| Cursor | 10,175 | 56.8% | 1.09 saat | 71.3% | 12.2% | 12.9% | 3.6% |
| Jules | 3,375 | 59.0% | 0.82 saat | 74.7% | 16.3% | 5.5% | 3.6% |

- Codex PR'larının çoğu dakikalar içinde ve resmî review olmadan merge ediliyor. Kullanıcı hesabıyla açılan ajan
  dalı PR'larının 93%'ünün repo sahibinden olmasıyla tutarlı (`notes/newcomers.md`): ajan sahibin kendi reposunda.
- Review'suz Copilot PR'larının 34.4%'ü 30 günde merge ediliyor; yalnız insan review'u alanlarda 79.7%, insan ve AI
  review'u alanlarda 88.6%.
- Copilot, 2025 Q2 → 2026 Q1: insan review'u 50.7% → 39.3%, AI review 10.4% → 25.4%, medyan merge süresi
  20.7 → 1.6 saat, 30 günde merge 42.9% → 61.4%.
- Codex, 2025 Q2 → 2026 Q1: AI review 9.0% → 28.2%, insan review'u 5.1% → 13.6%.

## Sınırlar
- Yalnız 100+ yıldızlı repolar; tüm ajan PR'larını temsil etmez.
- Review yokluğu inceleme yapılmadığı anlamına gelmez (yorum, eşli çalışma, CI). Merge oranı ve süresi kalite ölçüsü değil.
- Ajanlar farklı kullanım biçimlerine sahip (Codex: sahip kendi reposunda; Copilot/Devin: bot hesabı, ekip repoları);
  ajanlar arası farklar araçların kalitesi olarak okunmamalı.

## İnsanlar ajan PR'larına ne kadar dokunuyor?
Kaynak: `tables/aidev_human_touch.csv`, `tables/aidev_human_touch_merge.csv`, `logs/aidev_touch.log`. Kod: `ghai.aidev_touch`.
Aynı PR kümesi (Şubat 2026 sonuna kadar, 262,166 PR); yorum, review, force-push ve Copilot çalıştırmaları 30 günle sınırlı.
Commit olaylarında zaman yok; PR'daki tüm commit'ler sayıldı.

Tanımlar:
- Commit yazarı git yazar adıdır. Ajanın kendi adı (ör. `copilot-swe-agent[bot]`, `Devin AI`, `Cursor Agent`) "ajan",
  `[bot]`/`bot`/`-ci` ile biten "bot", geri kalanı "insan". "Merge branch …" gibi birleştirme commit'leri ayrı tutuldu.
- Codex ve Claude Code commit'leri kullanıcının adıyla yazıyor; bu iki ajanda insan commit'i ölçülemez.
- "Başka bir insan": PR'ın yazarı, Copilot'a işi veren kişi (ilk `copilot_work_started` olayı), botlar ve AI review
  botları dışındaki kullanıcı (yorum ya da resmî review).
- Force-push yalnız bot hesabının açtığı PR'larda sayıldı; kullanıcı hesabıyla açılan PR'larda ajan da kullanıcı
  adına push ediyor.

| Ajan | PR | Commit: ajan / insan / insan-merge | İnsan commit'i olan PR | Başka insan yorumu | Başka insan review'u | Başka insan (ikisinden biri) |
|---|---|---|---|---|---|---|
| Copilot | 81,629 | 74.3% / 18.8% / 5.6% | 20.7% | 12.1% | 17.3% | 24.3% |
| Devin | 10,279 | 75.6% / 18.4% / 5.0% | 17.7% | 18.6% | 40.8% | 50.2% |
| Cursor | 10,175 | 64.4% / 28.1% / 5.7% | 24.2% | 10.4% | 15.7% | 22.9% |
| Jules | 3,375 | 55.8% / 33.4% / 7.9% | 16.7% | 18.0% | 17.8% | 30.1% |
| Claude Code | 107,161 | ölçülemez | ölçülemez | 15.2% | 22.5% | 31.9% |
| Codex | 49,547 | ölçülemez | ölçülemez | 4.6% | 6.0% | 9.1% |

- Copilot PR'larının 43.5%'inde Copilot en az iki kez çalıştırılmış (ilk istekten sonra en az bir düzeltme isteği).
- Bot hesabının açtığı PR'larda insan force-push'u az: Copilot 4.9%, Devin 3.0%, Jules 3.3%.
- İnsanın dokunduğu PR'lar daha sık merge ediliyor (30 gün):

| Ajan | İnsan commit'i var / yok | Başka insan var / yok | Copilot ≥2 çalıştırma / 1 |
|---|---|---|---|
| Copilot | 74.1% / 53.6% | 72.4% / 53.2% | 70.4% / 48.3% |
| Devin | 76.8% / 55.5% | 74.7% / 43.7% | |
| Cursor | 74.7% / 51.2% | 70.8% / 52.7% | |
| Jules | 77.2% / 55.4% | 70.2% / 54.2% | |
| Claude Code | | 71.0% / 73.3% | |
| Codex | | 66.6% / 80.1% | |

- Codex ve Claude Code'da ters yön: başka bir insanın dokunmadığı PR'lar daha sık merge ediliyor. Bu PR'ların çoğu
  sahibin kendi reposunda açılıp hemen merge ediliyor (yukarıdaki medyan merge süreleri).
- Bu bir ilişki, neden değil: insanın ilgilendiği PR zaten merge edilmeye aday olan PR olabilir; terk edilen PR'a
  kimse dokunmaz.

Sınırlar: yazar adı eşleşmesi kaba (insan adı "bot" ile bitebilir, ajan başka adla yazabilir). Bir commit'i insan adıyla
yazılmış olması onu insanın yazdığını kanıtlamaz (yerelde başka bir AI aracıyla yazılmış olabilir).
