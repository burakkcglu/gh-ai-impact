# GitHub Innovation Graph: GH Archive düşüşünün bağımsız kontrolü

Kaynak: `tables/innovation_graph.csv`, `figures/fig_innovation_graph.pdf`, `logs/innovation_graph.log`.
Kod: `ghai.innovation_graph`. Veri: github.com/github/innovationgraph `data/` (CC0-1.0), commit 8d31adc0
(2026-12-16'da indirildi; son veri çeyreği 2026 Q2). Ham dosyalar `data/innovation_graph/` (git dışı).

## Yöntem
- Innovation Graph (IG): ekonomi başına çeyreklik git push, geliştirici hesabı, repo, organizasyon sayıları.
  Ekonomiler toplandı; `EU` satırı üye ülkelerle çift sayım olacağı için çıkarıldı. 100'den az geliştiricili
  ekonomiler yayımlanmıyor (push serisinde çeyrek başına 150–198 ekonomi).
- Datasheet: push'lar bot hesapları ve "insan aktivitesiyle açıklanamayacak hacimdeki" hesaplar hariç. Kullanıcı
  hesabıyla çalışan ajanlar (Claude Code, Codex) bu filtreden geçer.
- GH Archive: örneklem dosyası başına PushEvent (`event_capture_hourly.csv`; ay başına 6 saat), ay başına medyan,
  çeyrek başına ortalama. Botlar dahil.
- Search API: açılan PR'ların çeyrek toplamı (`search_monthly_totals.csv`, 2023'ten).
- Üç seri farklı şeyler ölçüyor; yalnız endeks olarak (2024 ortalaması = 100) karşılaştırıldı.

## Bulgular
| Çeyrek | IG push | IG push endeksi | GH Archive push/saat endeksi | Search API PR endeksi |
|---|---|---|---|---|
| 2025 Q1 | 177.7 M | 112.5 | 108.9 | 111.5 |
| 2025 Q2 | 209.2 M | 132.4 | 92.7 | 126.1 |
| 2025 Q3 | 215.0 M | 136.0 | 67.0 | 151.6 |
| 2025 Q4 | 246.8 M | 156.2 | 68.1 | 177.3 |
| 2026 Q1 | 319.8 M | 202.4 | 72.6 | 223.5 |
| 2026 Q2 | 407.6 M | 258.0 | 81.6 | 294.2 |

- IG'ye göre push'lar 2025 Q1'den 2026 Q2'ye 2.3 kat artıyor. Çeyreklik artış 2021–2024'te −6.7% ile +9.8%
  arasında (ortalama 3.7%); 2026 Q1'de +29.6%, Q2'de +27.4%.
- GH Archive'ın saatlik push sayısı aynı dönemde düşüyor. GH Archive / IG oranı (endeks) 2021 Q1 – 2025 Q1 arasında
  65–112 bandında; 2025 Q2'de 70.0, 2026 Q2'de 31.6.
- Bu, GH Archive'daki 2025–2026 düşüşünün GitHub'daki aktiviteden değil, GH Archive'ın olay toplamasından geldiğini
  bağımsız bir kaynakla gösteriyor (bkz. `notes/event_loss.md`). Mutlak sayıların Nisan 2025'te kesilmesi doğru.
- Search API PR serisi IG push serisiyle aynı yönde ve benzer hızda büyüyor. 2026'daki PR artışı Search API'ye özgü
  bir ölçüm sorunu gibi görünmüyor.
- Geliştirici hesabı sayısı da hızlanıyor: çeyreklik artış 2021–2024'te 4.4–7.1%, 2025 Q3 – 2026 Q2'de 7.2–8.7%.
  Repo sayısının çeyreklik artışı 2024'te 4.1–4.6%, 2026 Q2'de 6.0%. Push artışı hesap artışından çok daha hızlı:
  hesap başına push artıyor.

## Sınırlar
- IG konumu IP'ye göre atıyor; konumu belirlenemeyen ya da küçük ekonomilerdeki aktivite toplamda eksik. Bu pay
  bilinmiyor ama çeyrekler arasında büyük değişmesi beklenmez.
- IG bot filtresinin tanımı ve eşiği yayımlanmamış; filtre zamanla değiştiyse seriler etkilenir.
- GH Archive serisinde botlar var, IG'de yok. 2024'teki GH Archive sıçraması (2024 Q1 endeks 108.6, IG 96.9)
  muhtemelen bot push'ları; doğrulanmadı.
- IG verisi her çeyrek yeniden yayımlanıyor (eski dosyalar siliniyor); sayılar ileride değişebilir.
