# Opus 4.6 ve Opus 5.5 milestone'ları

## Tarihler (doğrulandı, 2026-12-16)
- **Opus 4.6: 2026-02-05.** Duyuru sayfası "Published Feb 5, 2026" (https://www.anthropic.com/news/claude-opus-4-6) ve Claude Platform release notes'ta "February 5, 2026" başlığı.
- **Opus 5.5: 2026-09-22.** Release notes'ta "September 22, 2026" başlığı (https://platform.claude.com/docs/en/release-notes/overview). Duyuru sayfasında (https://www.anthropic.com/claude-opus-5-5) tarih yok; arama motorlarında görülen 28 Eylül ve 18 Ekim tarihleri release notes ile uyuşmuyor.
- Diğer Claude modellerinin tarihleri aynı release notes'tan: `configs/model_releases.yaml`.

Her iki tarih de GH Archive'ın Ekim 2025 payload kırpmasından sonra. Bu yüzden commit mesajı gerektiren ölçüler GH Archive'dan değil, kontrol repolarının `git log`'undan (Linux, LLVM, nixpkgs, FreeBSD, QEMU) geliyor. PR sayıları için GitHub Search API var (`search_api_findings.md`).

## Yöntem
`ghai.model_versions`: commit mesajındaki AI trailer satırları (Assisted-by, Co-authored-by, Co-developed-by, Generated-by, AI-used-for). Değerde bir araç ya da model adı geçmeli. Değerdeki Claude model adı ve sürümü ayrıştırılıyor ("Claude:claude-opus-4-6", "Claude Opus 5.5", "Claude-Opus-4.8" gibi). Ay ataması **commit date**'e göre yapılıyor.

**Neden commit date:** author date'e göre Opus 5.5 adını taşıyan 25 commit ve Opus 4.8 adını taşıyan 19 commit modelin çıkışından önceye düşüyordu. Elle kontrol edilen 44 commit'in hepsinin commit date'i çıkıştan sonra. Trailer son revizyonda ekleniyor; rebase ise author date'i koruyor. Commit date ile hiçbir model çıkış tarihinden önce görünmüyor (`control_model_firstseen.csv`, `commits_before_release` sütunu hep 0). Bu, sürüm adlarının gerçek kullanımı yansıttığına dair bir kontrol.

## Bulgular
İlk görülme tarihleri (5 repo birlikte):

| Model | Çıkış | İlk görülme | Toplam commit |
|---|---|---|---|
| Opus 4.6 | 2026-02-05 | 2026-02-08 | 802 |
| Opus 4.7 | 2026-04-16 | 2026-04-17 | 362 |
| Opus 4.8 | 2026-05-28 | 2026-05-29 | 1,493 |
| Opus 5 | 2026-07-24 | 2026-07-25 | 1,502 |
| Opus 5.5 | 2026-09-22 | 2026-09-22 | 3,800 |

Opus 4.6 ve 5.5'in, Claude modelini sürümüyle adlandıran commit'ler içindeki payı (5 repo birlikte):

| Ay | Sürümlü Claude commit'i | Opus 4.6 | Opus 5.5 |
|---|---|---|---|
| 2026-01 | 24 | 0% | – |
| 2026-02 | 30 | 33.3% | – |
| 2026-03 | 123 | 75.6% | – |
| 2026-04 | 216 | 68.5% | – |
| 2026-05 | 350 | 33.4% | – |
| 2026-09 | 1,208 | 6.4% | 6.5% |
| 2026-10 | 2,041 | 0.6% | 67.8% |
| 2026-11 | 1,915 | 0.0% | 84.5% |
| 2026-12 (15'ine kadar) | 791 | 0.1% | 91.0% |

- Her yeni Opus sürümü 1–2 ay içinde en çok adı geçen Opus sürümü oluyor. Opus 4.6 → 4.7 → 4.8 → 5 → 5.5 sırası figürde açık (`figures/fig_model_versions.pdf`).
- Opus 5.5 çıktığı ay (9 gün) sürümlü Claude commit'lerinin %6.5'inde geçiyor; sonraki ay %67.8, Kasım'da %84.5, Aralık'ta %91.0. İlk tam aydaki pay Opus 4.6'nınkine yakın (%75.6, 123 commit), ama Opus 5.5'in tabanı çok daha geniş (2,041 commit) ve payı sonraki aylarda da artıyor. Önceki sürümler en yüksek paylarında %35–76 arasında kaldı.
- Opus 4.6 en yüksek payına (%75.6) çıkışından sonraki ayda ulaşıyor. Ancak o aylarda taban küçük (Mart'ta 123 commit), sayılar çoğunlukla LLVM ve Linux'tan geliyor.

GitHub Search API'de Claude GitHub uygulamasının açtığı PR'lar (`search_agent_share.csv`, `claude` grubu): Ocak 2026'da 903, Şubat'ta 2,143, Mart'ta 3,683. Eylül 2026'da 19,191, Ekim'de 11,943. Yani Opus 4.6'nın çıktığı ay bu sayı 2.4 katına çıkıyor. Opus 5.5 ayında ise artmıyor, ertesi ay düşüyor. Bu sayılar yalnız GitHub uygulamasıyla açılan PR'ları kapsar; Claude Code ile bir insan hesabından açılan PR'lar burada yok.

## Sınırlar
- Ölçü yalnız beyan eden commit'leri görüyor. Beyan kuralları repoya göre farklı tarihlerde geldi (Linux ve LLVM Ocak 2026, nixpkgs Mayıs 2026). Bu yüzden **commit sayısındaki artış** kısmen kuralların gelişini yansıtıyor. **Sürüm payları** bu etkiden daha az etkileniyor, çünkü yalnız beyan eden commit'ler arasında hesaplanıyor.
- Linux 2026-08-03'ten sonra "Assisted-by: LLM" kullanıyor ve model adı yazmıyor. Linux'un sürümlü commit sayısı bu tarihten sonra düşüyor. Payların bileşimi Eylül'den sonra ağırlıkla LLVM ve nixpkgs'ten geliyor.
- Birkaç değer var olmayan sürümleri adlandırıyor (opus 4.3, sonnet 4.8, opus 5.6, mythos 5.1; her biri 1–2 commit). Bunlar yazım hatası ya da modelin kendi sürümünü yanlış söylemesi olabilir. Tablolarda olduğu gibi duruyorlar.
- Betimsel bir karşılaştırma: model çıkışı ile pay değişimi aynı dönemde, ama başka nedenler de olabilir (fiyat, varsayılan model değişikliği, araç güncellemeleri).
