# Yazan × inceleyen (GH Archive, Ocak 2021 – Ekim 2025)

Kaynak: `tables/review_matrix.csv` (ay × PR yazarı sınıfı), `tables/review_matrix_agents.csv` (ajan aracı başına).
Kod: `ghai.review_matrix`. Girdi: `data/parquet/reviews` (PullRequestReviewEvent + PullRequestReviewCommentEvent).

## Yöntem
- Birim: örneklem penceresinde (ayda 6 saat) en az bir review olayı alan PR. PR yazarının kendi yorumları sayılmaz.
- PR yazarı sınıfı hesap adına göre (`configs/bots.yaml`): insan, AI ajanı, otomasyon, diğer bot. Kullanıcının
  kendi hesabıyla açılan ajan PR'ları (ör. `codex/` dalları) "insan" sayılır; ajan PR'ı sayısı alt sınırdır.
- İnceleyen: AI review botu (`configs/review_bots.yaml`), insan, ya da AI olmayan bot.
- PR yazarı alanı Kasım 2025'ten itibaren GH Archive'da yok (payload kırpması); seri Ekim 2025'te biter.
- 6 saatlik pencere bir PR'ın tüm review geçmişini göstermez; "yalnız AI" = o pencerede insan review'u görülmedi.

## Bulgular
İnsanların açtığı, review alan PR'lar:

| Ay | Review alan PR | Yalnız insan | Yalnız AI | İnsan ve AI |
|---|---|---|---|---|
| Haziran 2021 | 14,940 | 98.1% | 0.0% | 0.0% |
| Haziran 2023 | 18,196 | 97.5% | 0.04% | 0.0% |
| Haziran 2024 | 19,768 | 96.5% | 1.0% | 0.5% |
| Ocak 2025 | 18,685 | 94.7% | 2.6% | 0.7% |
| Haziran 2025 | 15,081 | 80.3% | 13.2% | 1.9% |
| Ekim 2025 | 13,603 | 73.3% | 19.6% | 2.3% |

- Copilot ajanının açtığı ve review alan 728 PR (Haziran–Ekim 2025): 94.6% yalnız insan, 2.3% yalnız AI.
- Devin, Jules ve Claude hesaplarının açtığı 85 PR: 29'u yalnız AI review aldı (sayılar küçük).
- Ekim 2025'e kadar tablo "AI yazıyor, AI inceliyor" değil: ajan PR'larını çoğunlukla insanlar inceliyor;
  AI'ın yalnız başına incelediği PR'ların çoğu insanların açtığı PR'lar.

## Sınırlar
- 2026 için PR yazarı yok; Search API ile ayrıca bakılacak (`author:app/... reviewed-by:app/...`).
- Review almayan PR'lar bu tabloda yok (payda review alan PR'lar).

## 2025–2026: Search API (`ghai.search_review_matrix`, `tables/search_review_matrix.csv`, `logs/search_review_matrix.log`)
GH Archive'da PR yazarı Kasım 2025'ten sonra yok; bu yüzden yazar grubu dal önekiyle (`head:copilot/` vb.) belirlendi.
Her grup ve ay için tüm PR'lar, karar review'u alan (`-review:none`: onay veya değişiklik isteği) ve AI review botunun
incelediği PR'lar (`reviewed-by:app/…`). İkisi iç içe değil (AI botları yorum review'u bırakıyor, `notes/review_bots.md`);
ikisi de grubun tüm PR'larına bölünür. Tüm sorgularda incomplete_results = false. "Diğer" = tüm PR'lar − dört dal grubu.

| Grup | PR (Kasım 2026) | Karar review'u, Eyl 2025 → Kas 2026 | AI review, Eyl 2025 → Kas 2026 |
|---|---|---|---|
| Diğer (ajan dalı değil) | 32,602,182 | 14.3% → 9.0% | 3.5% → 5.5% |
| claude/ | 3,142,182 | 3.9% → 1.5% | 25.2% → 5.1% |
| codex/ | 1,169,686 | 0.4% → 3.8% | 15.0% → 6.4% |
| cursor/ | 423,334 | 0.5% → 2.1% | 6.6% → 6.4% |
| copilot/ | 38,823 | 4.0% → 4.9% | 16.8% → 22.1% |

- Ajan dalı PR'larının en çok 5%'i onay veya değişiklik isteği alıyor; dal öneki olmayan PR'larda 9–16%.
- Ajan dallarının tüm PR'lar içindeki payı (dört önek): Eylül 2025 6.2%, Kasım 2026 12.8%.
- copilot/ PR'larında AI review payı 2026 boyunca 22–26%; diğer dallarda 2026 ortasından sonra düşüyor
  (claude/ Mart 7.6% → Kasım 5.1%, codex/ Mayıs 20.3% → Kasım 6.4%).
- AIDev-pop ile tutarlı (`notes/aidev.md`): Codex PR'larının 81.5%'i review almadan, medyan 2.4 dakikada merge ediliyor.

### Sınırlar
- "Karar review'u" insan demek değil, ama AI botlarının review'larının 96%'sı yorum; kalan kısım çoğunlukla insan.
- claude/ dalındaki PR'lar için `reviewed-by:app/claude` ajanın kendi uygulaması olabilir (Claude GitHub uygulaması hem
  PR açıyor hem review yazıyor); bu ayrıştırılamadı.
- Kasım 2026'da Copilot PR'larının çoğu kullanıcı hesabıyla açılıyor (`notes/copilot_drop.md`); dal öneki bu yüzden
  hesap yerine kullanıldı. Dal öneki olmayan ajan PR'ları "diğer"de kalıyor.
- Son aylar sağdan sansürlü (review'ların bir kısmı henüz gelmedi).
