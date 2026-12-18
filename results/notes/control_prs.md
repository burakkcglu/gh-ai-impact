# Kontrol repolarında PR'lar ve merge request'ler

Kaynak: `tables/control_prs_quarterly.csv`, `logs/control_prs.log`, `logs/control_prs_summary.log`. Kod: `ghai.control_prs`
(ham veri `data/control_prs/`, git dışı). Veri 17–18 Aralık 2026'da çekildi; son çeyrek (2026 Q4) yalnız Ekim–Kasım.
Politikalar: `notes/control_policies.md`.

## Yöntem
- Wine: gitlab.winehq.org API'sinden tüm merge request'ler (13,019; API'deki ilki Nisan 2022). Aralık 2026 hariç
  12,840. Durum, açılış ve merge zamanı. Başlık veya açıklamada AI aracı adı geçmesi (`AI_WORD`) sayılır;
  bu bir kullanım beyanı olmayabilir (hata raporu, ret, tartışma).
- Gentoo, FreeBSD, LLVM, nixpkgs (GitHub): Search API ile çeyrek başına açılan ve merge edilen PR sayısı, gövdesinde
  "Generated with Claude Code" geçen PR sayısı. Boyut ve süre için çeyrek başına rastgele 3 günün PR'ları (gün başına en
  çok 100, botlar hariç; GraphQL).
- Linux, QEMU, NetBSD'de katkı GitHub PR'ıyla yapılmıyor; dahil edilmedi.

## Uyarılar
- Gentoo ve FreeBSD'de PR'lar çoğu zaman elle push'lanıp kapatılıyor; GitHub'daki "merged" oranı (%1–4) kabulü
  göstermez. Bu iki repoda yalnız PR sayısı ve AI imzası yorumlanır.
- Son çeyreklerin merge oranı kesin değil: veri çekildiğinde bu PR'ların bir kısmı hâlâ açıktı. Düşüş kısmen bundan.
- AI imzası yalnız Claude Code'un varsayılan gövde satırı; diğer araçlar ve imzayı silenler sayılmaz (alt sınır).

## Wine (LLM kodu yasak, 2026; merge request, GitLab)
| Yıl | Açılan | Merge % | Hâlâ açık % | Merge'siz kapanan % | AI aracı adı geçen |
|---|---|---|---|---|---|
| 2022 (Nis–Ara) | 1,894 | 85.3 | 3.1 | 11.6 | 0 |
| 2023 | 2,865 | 85.0 | 2.8 | 12.2 | 0 |
| 2024 | 2,324 | 83.9 | 4.1 | 12.0 | 0 |
| 2025 | 2,760 | 82.9 | 5.1 | 12.0 | 0 |
| 2026 (Oca–Kas) | 2,997 | 76.6 | 12.4 | 11.0 | 30 |

- 2022–2025'te 9,843 merge request'in hiçbirinde AI aracı adı yok; 2026'da 2,997'nin 30'unda var (çeyreklik 2, 7, 15, 6).
- 2026'daki düşük merge oranı açık bekleyen MR'lardan: merge edilmeden kapanan pay her yıl %11–12.2, değişmiyor.
- Çeyreklik merge oranı 2022–2025'te %78.9–87.9, 2026'da %74.3–80.8. Medyan merge süresi 22–45 saat, yönsüz.

## Gentoo (AI yasak, Nisan 2024)
- Açılan PR çeyrek başına 2021–2025'te 942–1,480. 2026'da düşüyor: 828, 454, 354, 292 (Q4 iki ay). Bu düşüşün nedenine
  bakılmadı; AI yasağından iki yıl sonra geliyor.
- AI imzalı PR: 2021–2026 boyunca 0.
- Örnekteki PR'ların medyan boyutu 2021–2023'te 36–67.5 satır, 2024–2026'da 23.5–98; örnekler küçük (çeyrek başına 3–72 PR).

## FreeBSD (politika yok)
- Açılan PR çeyrek başına 8–189. AI imzalı PR ilk kez 2026 Q3'te: 152'nin 4'ü, Q4'te 144'ün 1'i.

## LLVM (beyanla serbest, Ocak 2026)
| Çeyrek | Açılan | Merge % | AI imzalı | AI imzalı % | Medyan satır (örnek) |
|---|---|---|---|---|---|
| 2024 Q4 | 8,133 | 85.6 | 0 | 0 | 46 |
| 2025 Q1 | 9,456 | 85.8 | 0 | 0 | 46.5 |
| 2025 Q2 | 9,878 | 85.6 | 0 | 0 | 47 |
| 2025 Q3 | 11,524 | 86.0 | 0 | 0 | 65 |
| 2025 Q4 | 9,937 | 85.0 | 1 | 0.010 | 51 |
| 2026 Q1 | 12,633 | 83.1 | 4 | 0.032 | 63 |
| 2026 Q2 | 14,127 | 80.9 | 6 | 0.042 | 56.5 |
| 2026 Q3 | 17,384 | 79.5 | 30 | 0.173 | 84 |
| 2026 Q4 (Eki–Kas) | 15,396 | 73.5 | 100 | 0.650 | 79 |

- LLVM PR'ları GitHub'a 2023 Q3'te taşındı (Phabricator'dan); öncesi karşılaştırılmaz.
- Açılan PR 2025 Q1'den 2026 Q3'e 1.84 kat. 2026 Q4'ün iki ayında 15,396: aylık 7,698, Q3'te aylık 5,795.
- AI imzalı PR payı küçük (en çok %0.65) ama 2026'da her çeyrek artıyor. LLVM politikası beyanı "Assisted-by:" trailer'ı
  ile istiyor; gövde imzası kullanımın yalnız bir kısmı (commit'lerde Assisted-by payı için `notes/control_policies.md`).
- Merge oranı 2024–2025'te %85–86, 2026'da %73.5–83.1; son çeyrekler açık PR'lar yüzünden kesin değil.
- Örnek PR boyutu 2026 Q3–Q4'te 79–84 satır, 2024–2025'te 37–65. Commit tarafındaki büyümeyle (`notes/control_edits.md`)
  aynı yönde.

## nixpkgs (beyanla serbest, Mayıs 2026)
| Çeyrek | Açılan | Merge % | AI imzalı | AI imzalı % |
|---|---|---|---|---|
| 2021 Q1 | 8,924 | 88.1 | 0 | 0 |
| 2023 Q1 | 14,046 | 89.0 | 0 | 0 |
| 2025 Q1 | 22,438 | 88.1 | 0 | 0 |
| 2025 Q3 | 24,190 | 86.5 | 4 | 0.017 |
| 2025 Q4 | 26,248 | 86.1 | 5 | 0.019 |
| 2026 Q1 | 27,132 | 85.1 | 23 | 0.085 |
| 2026 Q2 | 29,170 | 84.4 | 15 | 0.051 |
| 2026 Q3 | 29,403 | 84.2 | 37 | 0.126 |
| 2026 Q4 (Eki–Kas) | 25,221 | 80.5 | 186 | 0.737 |

- Açılan PR 2021'den beri her yıl artıyor (2021 Q1 → 2025 Q1 2.5 kat); artış AI ajan döneminden önce başlıyor.
  2026 Q4'ün iki ayında aylık 12,610, Q3'te aylık 9,801.
- AI imzalı PR ilk kez 2025 Q3'te; 2026 Q4'te 186 (%0.74).
- Örnek PR'ların medyan boyutu bütün dönemde 6–12 satır, 1 dosya (paket güncellemeleri); değişmiyor.
- Merge oranı 2021–2025'te %86.1–90.0, 2026'da %80.5–85.1; son çeyrekler açık PR'lar yüzünden kesin değil.

## Özet
- AI yasağı olan Gentoo'da AI imzalı PR yok. Wine'da 2026'ya kadar AI aracı adı geçen merge request yok, 2026'da 30.
- AI'a izin veren LLVM ve nixpkgs'de imzalı PR'lar 2026'da artıyor, en çok 2026 Q4'te (%0.65 ve %0.74). İki repoda da
  PR hacmi artıyor; LLVM'de PR boyutu da. Hacim artışını AI'a bağlamak için bu veri yetmez: imzalı PR'lar toplamın
  %1'inden az ve nixpkgs'deki artış 2021'de başlıyor.
- FreeBSD'de (politika yok) imzalı PR 2026 Q3'ten beri birkaç tane.
