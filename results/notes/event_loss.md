# 24 Mayıs 2025 olay kaybı: ne kadar ve hangi olaylarda?

Kaynak: `tables/event_capture_hourly.csv` (432 saatlik dosya), `tables/search_monthly_totals.csv`,
`tables/event_loss_monthly.csv`; loglar `logs/event_loss_ids.log`, `logs/event_loss_search.log`. Kod: `ghai.event_loss`.

## Yöntem
- **Id kapsaması:** GitHub olay id'leri artan sayılar. Bir saatlik dosyada olay sayısı / (en büyük id − en küçük id + 1).
  Paydada özel repoların olayları da var; düzey anlamlı değil, değişimi anlamlı.
- **Tip başına, dış kaynakla:** örneklemdeki açılan PR, açılan issue ve oluşturulan repo sayısının Search API'deki
  aylık sayıya oranı (`is:pr created:`, `is:issue created:`, repo araması `created:`).
- Endeks: Haziran 2024 – Mayıs 2025 medyanı = 100.
- Olay tiplerinin ve push yapan hesap türlerinin payı, kayıptan önce ve sonra.

## Bulgular
| Ay | Id kapsaması | Endeks | PR / Search | Issue / Search | Repo / Search | Örneklemdeki olay |
|---|---|---|---|---|---|---|
| 2025-05 | 0.100 | 88.8 | 89.3 | 99.8 | 89.1 | 1,606,750 |
| 2025-06 | 0.057 | 50.8 | 54.9 | 56.4 | 54.1 | 969,711 |
| 2025-07 | 0.061 | 53.9 | 48.6 | 53.8 | 54.6 | 986,621 |
| 2025-08 | 0.055 | 49.0 | 50.2 | 107.5 | 50.6 | 995,007 |
| 2025-09 | 0.054 | 47.8 | 55.5 | 51.8 | 50.3 | 1,001,568 |

- Kayıp, Mayıs 2025 öncesi düzeye göre yaklaşık yarı: dört ölçü Haziran–Eylül 2025'te 48–56 arasında (Ağustos
  issue oranı hariç; issue serisi spam patlamalarıyla oynak, ör. Kasım 2024'te endeks 406 ortalamayı bozduğu için
  medyan kullanıldı). Literatürdeki "%30–40" ile uyumlu: örneklemdeki olay sayısı Mayıs → Haziran 38% düştü;
  GitHub aynı sürede büyüdüğü için gerçeğe göre kayıp daha büyük.
- Kayıp olay tiplerine eşit dağılıyor. Payların medyanı, Haziran 2024 – Mayıs 2025 → Haziran–Eylül 2025:
  PushEvent 59.7% → 60.0%, PullRequestEvent 6.9% → 7.4%, CreateEvent 12.3% → 13.1%, WatchEvent 3.7% → 3.2%;
  diğer tiplerde değişim 0.4 puandan az.
- Push yapan hesap türleri: otomasyon hesaplarının payı Mart–Mayıs 2025'te 21.7–22.5%, Haziran–Eylül 2025'te
  20.8–25.1%; Haziran'da kırılma yok.
- AI payına etkisi: ajan dalı PR payı GH Archive örneğinde Haziran 2025 8.1%, Eylül 6.5%; aynı aylarda Search API'de
  (dört önek, tüm ay) 6.4% ve 6.2% (`search_review_matrix.csv`). Kayıp AI payını aşağı çekmiyor.
- Ekim 2025: tüm ölçüler daha da düşük (37.9–43.4).
- Ekim 2021 id kapsaması 0.038 (diğer aylar 0.10–0.20): mutlak sayılardan bu ayın çıkarılması doğru.

## Sonuç (rapor için)
- Mutlak sayılar Mayıs 2025'ten sonra raporlanmaz (karar değişmedi; kayıp yaklaşık yarı).
- Oranlar Eylül 2025'e kadar raporlanabilir: kayıp tipler ve hesap türleri arasında eşit, ve AI PR payı dış kaynakla
  aynı düzeyde. Tip içinde kaybın rastgele olduğu test edilemedi.

## Sınırlar ve ek gözlemler
- 2025-10-08 16:00'dan itibaren dosyalarda iki kopuk id dizisi var; id kapsaması bu saatten sonra hesaplanmıyor.
- Uzatma örneği: 2025-10-08 17:00 dosyasında yalnız 986 olay. Kasım 2025'ten itibaren örneklemde depo oluşturma
  CreateEvent'i yok (0). Açılan PR oranı Mart 2026'da 5.8, Haziran 2026'da 0.9 (endeks); 2026 sayıları kullanılamaz.
