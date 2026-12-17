# "İnsan" serilerindeki script hesapları

Kaynak: `tables/script_monthly.csv`, `script_milestones.csv`, `script_ai_share.csv`, `script_peaks.csv`,
`logs/script_accounts.log`. Kod: `ghai.script_accounts`.

## Yöntem
- Adında `[bot]` olmayan ve bot listemizde bulunmayan hesaplar "insan" sayılıyordu. Bir kısmı 6 saatlik pencerede elle
  yapılamayacak kadar olay üretiyor.
- Bir ayın penceresinde eşiği aşan hesap o ay "yüksek hacimli" sayılır, bütün olayları çıkarılır.
  Ana eşik: en az 360 push (dakikada bir), 50 yeni repo ya da 50 açılan PR. Gevşek: 720 / 100 / 100. Sıkı: 120 / 20 / 20.
- Eşikler bizim seçimimiz. Çıkarılan bir hesap insan olabilir, eşiğin altında kalan script'ler de vardır.

## Zirveler
- **2024 başı (push):** Ocak–Nisan 2024'te ana eşik 89–115 hesap çıkarıyor; bunlar push'ların 35.2–45.0%'i. Şubat 2024
  882,198'den 485,484'e iniyor. Zirve aylarında tek bir hesap push'ların 12.5–23.4%'ünü atmış. En büyük 10 hesabın çoğunda
  commit'lerin hepsi aynı mesajı taşıyor (`script_peaks.csv`, `top_message_pct`).
- **Ekim 2022 (yeni repo):** 146 hesap çıkarılınca yeni repo 78,281'den 45,500'e iniyor (−41.9%), komşu ayların düzeyine
  (49,442 ve 48,601) yakın ve biraz altında. En büyük hesapların her biri 6 saatte 600'den fazla repo açmış.
- Ara raporda "açıklanamadı" denen iki zirve büyük ölçüde bu hesaplardan geliyor.

## Ana sonuçlara etkisi (ana eşik)
| Ölçü | Çıkarılmadan | Çıkarılınca |
|---|---|---|
| Push, Şub–Nis 2025 (Oca–Haz 2021 = 100) | 175.0 | 165.3 |
| Açılan PR | 157.0 | 148.8 |
| Yeni repo | 156.3 | 162.7 |
| ChatGPT ±6 ay, push | +15.4% (62. yüzdelik) | +17.6% (85.) |
| Copilot GA ±6 ay, push | +15.3% (58.) | +13.0% (75.) |
| Placebo 5.–95. yüzdelik, push | −17.2 / +50.4% | −3.0 / +24.4% |
| AI imzalı commit payı, insan hesapları, Eylül 2025 | 0.74% | 0.81% |
| Ajan PR payı, insan hesapları, Eylül 2025 | 9.49% | 9.96% |

- Copilot GA ve ChatGPT farkları üç eşikte de placebo aralığının içinde (71.7–85.0. yüzdelik). Önceki sonuç değişmiyor.
- GPT-4 sonrasındaki düşüş çıkarılınca küçülüyor (push −7.7% → −4.1%), ama hâlâ dağılımın alt ucunda.
- AI payları çok az değişiyor. 2025'te insan hesaplarındaki 13,516 AI imzalı commit'in 0'i, 9,724 ajan PR'ının 95'i ana
  eşikteki hesaplardan geliyor.
- `fig_trends` üst panosu ana eşikle çizildi; ince çizgi çıkarılmadan önceki seri.
