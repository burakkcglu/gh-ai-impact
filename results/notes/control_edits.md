# Kontrol repolarında değişiklik boyutu ve PR'lar

Kaynak: `tables/control_edits_halfyear.csv`, `control_edits_ai.csv`, `logs/control_edits_*.log`. Kod: `ghai.control_edits`.

## Yöntem
- 8 repo, Ocak 2021 – Kasım 2026, repo × ay başına rastgele 60 commit (merge hariç), toplam 34 bin civarı. Satır ve dosya
  sayıları GitHub GraphQL'den (Wine, QEMU, NetBSD için GitHub aynası; commit kimlikleri aynı). Eksik commit yok.
- Aralıklar medyan için bootstrap %95. Ayrıca AI izli commit'lerden repo başına en çok 600.

## Commit başına değişen satır (medyan)
| Repo | Politika | 2021 H1 | 2022 H2 | 2024 H2 | 2025 H2 | 2026 H2 |
|---|---|---|---|---|---|---|
| Gentoo | yasak | 6 | 6.5 | 16.5 | 14 | 10 (4–35) |
| NetBSD | yasak | 17 | 12 | 14 | 11 | 14 (11–18) |
| Wine | yasak (2026, tarih kesin değil) | 30.5 | 28 | 30.5 | 26 | 22.5 (17–30) |
| QEMU | yasak, Aralık 2026'da gevşedi | 21 | 17 | 17 | 17.5 | 18 (15–22) |
| Linux | beyanla serbest | 10 | 14.5 | 13 | 14 | 12 (10–14) |
| nixpkgs | beyanla serbest | 6 | 4 | 6 | 6 | 6 (5–6) |
| FreeBSD | politika yok | 14 | 11 | 10 | 13 | 20 (17–24) |
| LLVM | beyanla serbest | 58 | 41 | 46.5 | 42 | 77 (62–93) |

- LLVM ve FreeBSD'de medyan 2026 H2'de, 2024 H2'ye göre daha büyük ve aralıklar çakışmıyor (LLVM 36–55 → 62–93; FreeBSD
  9–13 → 17–24). LLVM'in 2021 H1 aralığı (38–67) ile ise çakışıyor.
- Gentoo, NetBSD, Wine, QEMU, Linux ve nixpkgs'de 2024 H2 ile 2026 H2 aralıkları çakışıyor: boyutta görünür değişim yok.
- Linux ve nixpkgs AI'a izin verdiği halde değişmiyor. Yani "serbest olan büyüdü, yasak olan büyümedi" diye düz bir ayrım yok.

## AI izli commit'ler, aynı repo ve aynı aylar
| Repo | AI izli medyan | İzsiz medyan | AI izli ≥ 100 satır | İzsiz ≥ 100 satır |
|---|---|---|---|---|
| nixpkgs | 13 (11–17) | 6 | 12.5% | 4.4% |
| LLVM | 94 (79–110) | 80 | 48.7% | 46.7% |
| Linux | 12 (10–13) | 13 | 13.4% | 10.5% |
| FreeBSD | 20 (15–32) | 20 | 30.3% | 18.3% |

- Açık fark yalnız nixpkgs'de. Beyan eden geliştirici ve iş türü farklı olabilir; bu bir etki ölçümü değil.
