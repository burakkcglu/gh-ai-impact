# Rapor sağlamlığı: bootstrap güven aralıkları ve placebo milestone'lar

Kaynak: `tables/bootstrap_ci.csv`, `tables/placebo_milestones.csv`. Kod: `ghai.robustness` (ara veri
`data/parquet/repo_month`, git dışı).

## Bootstrap
- Her ay için repo düzeyinde Poisson bootstrap (B = 500, tohum 411): aynı repodaki commit ve PR'lar bağımsız değil.
- Tahminler ana serilerle aynı (`monthly_ai.csv`, `monthly_ratios.csv`, `review_share_monthly.csv`; en büyük fark
  yuvarlama, 0.005 puan).
- Örnek %95 aralıklar:
  - AI imzalı commit payı Eylül 2025: 0.587% (0.541–0.631)
  - Ajan PR payı Haziran 2025: 8.11% (7.52–8.69)
  - Eylül 2025: 6.67% (6.14–7.21)
  - İnsan PR'ı merge oranı Eylül 2025: 82.4% (81.1–83.7); Haziran 2023: 86.2% (85.4–87.1)
  - Ajan PR'ı merge oranı Eylül 2025: 89.3% (87.3–91.2)
  - AI review payı Eylül 2025: 16.5% (15.6–17.4)
- Ajan merge oranı 2025 öncesinde çok az PR'a dayanıyor (ör. Ocak 2025: 36 PR, aralık 41–92%); raporlanmamalı.
- Raporda bir farktan söz edilirken iki ayın aralıklarının çakışıp çakışmadığı yazılır. Çakışmayan aralık
  istatistiksel test yerine geçmez; "significantly" kullanılmaz.

## Placebo milestone'lar
- Her metrik için ±6 ay ortalama farkı, serideki her uygun ay için hesaplandı (sayılarda % değişim, oranlarda
  yüzde puan). Gerçek milestone'un farkı bu dağılımda kaçıncı yüzdelikte?
- Sayılar (insan push, açılan PR, yeni repo; 2021-01 – 2025-04, Ekim 2021 hariç; 30 placebo ayı):
  - Copilot GA: push +15.3% (58. yüzdelik), PR +15.6% (75.), yeni repo +25.2% (88.)
  - ChatGPT: push +15.4% (62.), PR +16.9% (82.), yeni repo +3.5% (42.)
  - GPT-4: push −7.7% (22.), PR −5.3% (2.), yeni repo −11.8% (2.)
  - Placebo dağılımı push için: medyan +8.0%, 5.–95. yüzdelik −17.2% / +50.4%.
- İnsan merge oranı: dört milestone'da da fark −1.0 ile +1.1 puan arasında; placebo 5.–95. yüzdelik −2.6 / +1.2.
- AI imzalı commit, ajan PR ve AI review payı: Claude Code önizlemesinde (2025-02) 96.7. yüzdelik; önceki üç
  milestone'da fark yok (seriler 2024'e kadar ~0).
- Yorum: ChatGPT ve Copilot sonrasındaki mutlak artışlar her ay için hesaplanan aynı farkın tipik aralığında;
  "araç çıkışından sonra aktivite arttı" denemez. GPT-4 sonrasındaki düşüş olağandışı ama mevsimsel olabilir
  (Mart sonrası aylar). AI izleri yalnız 2025'te belirgin.
- Sınırlar: pencereler örtüşüyor (placebo ayları bağımsız değil); dağılım serinin genel eğilimini içeriyor.
