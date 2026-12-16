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

## Ajan PR'larının dili (Search API, 2025 Q3 – 2026 Q4)
Kaynak: `tables/search_agent_language.csv`, `logs/search_agent_language.log`. Kod: `ghai.search_agent_language`.
`is:pr created:<çeyrek> language:<dil>` ve `head:claude/`, `codex/`, `cursor/`, `copilot/`; 360 sorgu, hiçbiri
eksik dönmedi. 2026 Q4 yalnız Ekim–Kasım. Ajan payı = dört dal önekinin toplamı / o dildeki tüm PR'lar.

| Dil | 2025 Q3 | 2026 Q1 | 2026 Q4 | 2026 Q4 `claude/` | 2026 Q4 `codex/` |
|---|---|---|---|---|---|
| Tümü | 6.04% | 8.99% | 13.17% | 8.20% | 3.60% |
| HTML | 9.50% | 13.62% | 23.85% | 17.89% | 3.40% |
| JavaScript | 7.45% | 10.96% | 19.74% | 13.07% | 4.77% |
| TypeScript | 6.60% | 10.12% | 14.84% | 9.44% | 3.70% |
| Python | 11.43% | 12.34% | 12.46% | 6.82% | 4.38% |
| C++ | 5.11% | 7.05% | 11.97% | 6.62% | 4.37% |
| Rust | 3.76% | 6.55% | 11.26% | 6.92% | 3.66% |
| C# | 7.21% | 8.46% | 10.36% | 6.15% | 3.16% |
| PHP | 8.90% | 11.03% | 9.13% | 5.58% | 2.39% |
| Go | 2.22% | 3.79% | 6.50% | 3.36% | 2.61% |
| Jupyter Notebook | 5.14% | 7.42% | 6.48% | 3.69% | 1.98% |
| Java | 2.63% | 3.93% | 5.88% | 3.00% | 2.30% |

- Ajan dalı payı en yüksek web dillerinde: 2026 Q4'te HTML 23.85%, JavaScript 19.74%. En düşük Java (5.88%) ve
  Go (6.50%).
- 2025 Q3'te en yüksek pay Python'da (11.43%), neredeyse tamamı `codex/` (9.29%). Python'un payı sonra yatay
  kalıyor (2026 Q4 12.46%); artış başka dillerden geliyor.
- Farkı `claude/` yapıyor: 2026 Q4'te HTML'de 17.89%, Java'da 3.00%. `codex/` payı dillere daha eşit dağılıyor
  (1.98–4.77%).
- Dal öneki alt sınır (bkz. `notes/pr_explosion.md`: Kasım 2026'da Claude Code gövde imzası 29.3%, `claude/` dalı
  8.4%). Dillerin sıralaması imzasız PR'larda farklı olabilir.
