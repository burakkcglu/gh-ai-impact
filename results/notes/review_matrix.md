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
