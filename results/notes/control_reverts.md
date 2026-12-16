# Kontrol repoları: AI izli commit'ler daha sık geri alınıyor mu?

Kaynak: `tables/control_reverts.csv`. Kod: `ghai.control_reverts`. Girdi: kontrol repolarının `git log`'u ve
`tables/control_ai_commits.csv` (AI izli commit'ler).

## Yöntem
- Geri alma: "This reverts commit <sha>" satırı; "Reverts <owner>/<repo>#<n>" satırı (PR numarası, konu satırı
  "(#<n>)" ile biten commit'e eşlenir). LLVM'de 5 örnek elle kontrol edildi, beşi de doğru eşleşti.
  Hedefi belirtmeyen revert'ler (yalnız konu satırında "Revert ...") sayılmaz; iki grup için aynı kayıp.
- Eşit gözlem süresi: commit tarihinden sonra 30 / 90 gün içinde geri alındı mı. Yalnız bugünden en az 30 / 90 gün
  önceki commit'ler. Dönem: repodaki ilk AI izli commit'in ayından itibaren. Tarih: commit date.
- "Aynı geliştiriciler": yalnız en az bir AI izli commit'i olan yazarların commit'leri.
- Aralıklar %95 Wilson.

## Bulgular (90 gün; 30 gün aynı yönde)
| Repo | AI izli: geri alınan | Diğer, aynı dönem | Diğer, aynı geliştiriciler |
|---|---|---|---|
| LLVM | 2.05% (56 / 2,731; 1.58–2.65) | 2.81% (2.68–2.94) | 2.80% (2.62–3.00) |
| Linux | 0.16% (6 / 3,797; 0.07–0.34) | 0.22% (0.19–0.25) | 0.22% (0.16–0.28) |
| nixpkgs | 0.26% (4 / 1,550; 0.10–0.66) | 0.24% (0.22–0.27) | 0.12% (0.10–0.15) |

30 gün: LLVM 1.67% (1.37–2.03) vs 2.61% (2.49–2.73).

- LLVM'de AI izli commit'ler daha az geri alınmış; aralıklar çakışmıyor. Linux ve nixpkgs'de fark yok
  (aralıklar çakışıyor, geri alınan AI izli commit sayısı 6 ve 4).
- FreeBSD (48 AI izli commit), QEMU (32) ve NetBSD (1) için sayılar karşılaştırmaya yetmiyor.

## Sınırlar
- AI izi beyana dayanıyor. Beyan eden geliştiriciler ve beyan edilen işler (ör. küçük düzeltmeler) farklı olabilir;
  bu, LLVM'deki farkı açıklayabilir. Sonuç "AI izli kod daha kaliteli" diye okunmamalı.
- Revert yalnız bir kalite göstergesi; sonradan düzeltilen hatalar (fix commit'leri) sayılmıyor.
