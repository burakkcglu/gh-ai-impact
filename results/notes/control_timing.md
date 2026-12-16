# Kontrol repoları: AI izli commit'lerin saati ve günü

Kaynak: `tables/control_timing.csv`. Kod: `ghai.control_timing`.

## Yöntem
- Yazar tarihi (`git log %aI`) yazarın kendi saat dilimini taşır; saat ve gün yazarın yerel saatine göre.
  (GH Archive örneklemi hep Çarşamba 12–17 UTC olduğu için bu ölçü orada yapılamıyor.)
- Yalnız ilk AI izli commit'ten sonraki dönemde hem AI izli hem izsiz commit'i olan yazarlar. En az 200 AI izli
  commit'i olan repolar.

## Bulgular (AI izli / aynı yazarların diğer commit'leri)
| Repo | Yazar | Hafta sonu | Gece 22–06 | Mesai 09–17 |
|---|---|---|---|---|
| Linux | 672 | 18.1% / 10.7% | 20.1% / 11.0% | 54.4% / 68.1% |
| LLVM | 629 | 9.1% / 10.8% | 13.4% / 10.5% | 63.4% / 64.2% |
| nixpkgs | 502 | 24.2% / 27.0% | 18.9% / 29.2% | 52.5% / 42.3% |
| FreeBSD | 18 | 20.3% / 21.5% | 10.4% / 27.1% | 58.9% / 48.0% |

- Ortak bir yön yok. Linux'ta AI izli commit'ler hafta sonu ve gece daha sık; nixpkgs ve FreeBSD'de gece daha az,
  mesai saatinde daha sık. LLVM'de fark küçük.
- Pay, commit sayısıyla ağırlıklı: çok AI izli commit'i olan birkaç yazar sonucu etkileyebilir.
