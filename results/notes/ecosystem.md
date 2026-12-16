# Dil kırılımı ve commit granularity (GH Archive, Ocak 2021 – Eylül 2025)

Kaynak: `tables/pr_language_monthly.csv`, `tables/pr_language_ai.csv`, `tables/granularity_monthly.csv`.
Kod: `ghai.ecosystem`.

## Dil (açılan PR'lar, repo dili; en sık 12 dil, gerisi "Other")
İnsan hesaplarının açtığı PR'larda pay:

| Dil | Haz 2021 | Haz 2023 | Haz 2025 | Eyl 2025 |
|---|---|---|---|---|
| TypeScript | 8.6% | 12.7% | 16.7% | 17.6% |
| Python | 11.1% | 11.4% | 13.0% | 12.6% |
| JavaScript | 16.3% | 15.0% | 10.0% | 9.8% |
| Rust | 1.2% | 2.1% | 2.5% | 2.8% |
| Ruby | 4.4% | 3.4% | 1.3% | 1.6% |

- TypeScript'in payındaki artış 2021'de başlıyor; JavaScript'ten TypeScript'e geçiş AI araçlarından önce var.
- Haziran–Eylül 2025, AI işaretli PR'lar (ajan hesabı veya ajan dal öneki; 11,184 PR) ve insan PR'ları (92,726):
  Python 24.4% vs 12.9%, JavaScript 16.8% vs 10.1%, TypeScript 17.3% vs 17.3%, Java 2.4% vs 6.4%, Go 1.8% vs 4.3%.
  AI işaretli PR'lar Python ve JavaScript repolarında daha sık.

## Granularity (insan aktörler)
- Kapanan ve merge edilen PR'larda commit sayısı medyanı her ay 1; tek commit'li PR payı 51–53% arasında, değişmiyor.
- Merge edilen PR'ın medyan boyutu (eklenen + silinen satır; aylık medyanların yıllık medyanı): 2021: 47, 2022: 46,
  2023: 49, 2024: 50.5, 2025 (Oca–Eyl): 65. Artış 2025'te.
- Push başına commit ortalaması 3.2'den (2021) 4.8'e (2025) çıkıyor, ama tek commit'li push payı da 83%'ten 88%'e
  çıkıyor: ortalama birkaç çok büyük push'tan etkileniyor. Raporda medyan ve paylar kullanılmalı.
