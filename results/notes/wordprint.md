# Sözcük parmak izi: AI izli commit'lere özgü kelimeler izsiz commit'lerde

Kaynak: `tables/wordprint_lexicon.csv`, `tables/wordprint_monthly.csv`, `tables/wordprint_panel.csv`,
`logs/wordprint_series.log`. Kod: `ghai.wordprint`.

## Yöntem
- **Kelime listesi (25 kelime):** AI izli insan commit'leri (Haziran–Eylül 2025, 9,124 mesaj) ve ChatGPT öncesi izsiz
  commit'ler (2022, 268,467 mesaj) karşılaştırıldı. İki grupta da yalnız 150–1,500 karakterlik mesajlar (uzunluk
  etkisini azaltmak için), repo başına en fazla 20. Belge frekansı log-odds >= 2.5 ve AI izli mesajlarda pay >= 1%.
- Araç adları ve ürün/arayüz terimleri (railway, supabase, hero, gradient, responsive, ...) çıkarıldı: bunlar üslubu
  değil, AI ile yapılan işin türünü ölçüyor. Liste: comprehensive, professional, enhanced, maintains, technical,
  reliability, detailed, separation, graceful, enhance, proper, critical, throughout, benefits, maintain, maintaining,
  essential, architecture, practices, troubleshooting, compliance, complete, patterns, focused, management.
- **Seri:** izsiz, insan aktörlü, distinct commit'lerde listedeki kelimelerden en az birini içeren mesajların payı,
  uzunluk grubuna göre (kısa < 80, orta 80–299, uzun >= 300 karakter).
- 2022 seçimde kullanıldı; 2021 ve 2023 seçimde kullanılmadı (kontrol yılları).

## Bulgular
| Yıl | Uzun | Orta | Kısa |
|---|---|---|---|
| 2021 | 6.0% | 1.31% | 0.33% |
| 2022 (seçim) | 5.4% | 1.34% | 0.32% |
| 2023 | 5.8% | 1.35% | 0.33% |
| 2024 | 6.7% | 2.14% | 0.31% |
| Haz–Eyl 2025 | 26.0% | 6.25% | 0.53% |
Eylül 2025: uzun 29.6%, orta 7.5%.

- 2021–2023 düz (seçimde kullanılmayan iki yıl seçim yılıyla aynı düzeyde); artış 2024 sonunda başlıyor.
- **Aynı repolar** (hem 2023'te hem Haziran–Eylül 2025'te izsiz commit'i olan): uzun mesajlarda 6.2% → 9.8%
  (4,416–6,688 repo), orta 1.36% → 2.02%, kısa 0.27% → 0.33%.
- Popülasyondaki artışın çoğu repo karışımından (2025'te çok commit atan yeni projeler); eski repolarda artış var
  ama daha küçük.

## Sınırlar
- Bu bir tespit yöntemi değil: beyansız AI kullanımının ölçüsü olarak okunmamalı. İnsanlar da bu kelimeleri
  kullanmaya başlamış olabilir (AI çıktılarından etkilenme), ya da yeni proje türleri bu kelimeleri gerektiriyor olabilir.
- Liste AI izli commit'lerden seçildi; AI izli commit'lerin çoğu Claude Code'dan (commit mesajı üslubu bir araca özgü).
- Kelime listesindeki seçimler (eşikler, çıkarılan alan terimleri) sonucu etkiler; liste dosyada sabit.
