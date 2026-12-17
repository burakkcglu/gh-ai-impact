# Revert payı, issue sayıları, script'siz merge oranı

Kaynak: `tables/monthly_reverts.csv`, `monthly_issues.csv`, `monthly_merge_filtered.csv`, `figures/fig_pr_metrics.pdf`,
`logs/extra_metrics.log`. Kod: `ghai.extra_metrics`. "Script'siz" = `ghai.script_accounts` ana eşiği.

- **Merge oranı** (insan PR'ları, script'siz, aylık ortalama): 2021 86.4%, 2022 86.4%, 2023 86.5%, 2024 86.1%, 2025 (Oca–Eyl)
  85.8%. Script'ler dahilken 84.0 → 82.0%. Görünen düşüşün çoğu yüksek hacimli hesaplardan.
- **PR boyutu** (medyan satır, script'siz): 2021 46, 2022 48, 2023 50, 2024 50, 2025 58. Artış Mart 2025'te başlıyor
  (Şubat 50, Mart 59, Mayıs 66, Eylül 60).
- **Revert payı** (insan commit'leri, script'siz): 2021 0.251%, 2022 0.244%, 2023 0.250%, 2024 0.230%, 2025 0.204%. Artmıyor,
  hafif düşüyor. Yalnız standart revert mesajları sayılır; elle geri alınan değişiklikler görünmez.
  - Kasım 2022'de tek aylık sıçrama var (0.35%, 2,010 commit). 1,107 repoya yayılıyor, en büyük hesap 99 commit; nedeni bulunamadı.
- **Issue:** açılan issue aylık ortalaması 2021'de 13,372, 2025 Ocak–Nisan'da 15,898 (script'siz). Olaylarda açılış zamanı
  tutulmadığı için issue kapanma süresi hesaplanmadı.
- **PR açık kalma süresi** figüre konmadı: örnekleme saatine çok bağlı (`notes/alt_sample.md`).
