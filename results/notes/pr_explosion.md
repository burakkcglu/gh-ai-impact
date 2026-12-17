# 2026 PR patlaması: neyin büyüdüğü

Kaynak: `tables/search_pr_composition.csv` (ay × sorgu), `tables/search_pr_growth.csv` (dönem farkları),
`figures/fig_pr_composition.pdf`, `logs/search_pr_composition.log`. Kod: `ghai.search_pr_composition`
(`fetch`, `summary`). Sorgular 16 Aralık 2026'da çekildi; 1,035 sorgunun hiçbiri `incomplete_results` dönmedi.

## Yöntem
- GitHub Search API, `is:pr created:<ay>` ve bir niteleyici. Ocak 2025 – Kasım 2026, 23 ay.
- Dal önekleri `head:<önek>` ile. `head:` dal adının başıyla eşleşiyor (`head:dev` `develop` ve `devin/`'i de
  sayar); bu yüzden `main`, `dev`, `develop` bileşenlere girmedi, "diğer"de kaldı.
- Bileşenler: ajan dalları (`claude/`, `codex/`, `cursor/`, `copilot/`, `devin/`), otomasyon botları
  (`author:app/` dependabot, renovate, github-actions, pre-commit-ci), "conventional" dallar (`feat/`, `fix/`,
  `feature/`, `chore/`, `docs/`, `refactor/`, `test/`, `bugfix/`, `hotfix/`), `patch-` (web arayüzü), `master`,
  ve geri kalan "diğer". Bileşenler yaklaşık olarak ayrık: bir bot `fix/` dalından PR açarsa iki kez sayılır.
- Durumlar (`is:merged`, `comments:0`, `-review:none` ...) çekildiği güne göre: son aylardaki PR'ların bir kısmı
  hâlâ açık.

## Büyüme
| | Ocak 2025 | Eylül 2025 | Mart 2026 | Kasım 2026 |
|---|---|---|---|---|
| Açılan PR | 4.77 M | 7.51 M | 12.12 M | 37.37 M |
| Ajan dalları | 0.05% | 6.22% | 10.16% | 13.01% |
| `feat/`, `fix/` ve diğer conventional dallar | 8.49% | 9.25% | 16.71% | 32.44% |
| Otomasyon botları | 22.91% | 26.74% | 20.06% | 11.61% |
| Diğer | 60.88% | 50.93% | 48.20% | 42.70% |

Büyümenin bileşenlere dağılımı (`search_pr_growth.csv`, `share_of_growth_pct`):

| Dönem | PR artışı | Ajan dalları | Conventional dallar | Otomasyon | Diğer |
|---|---|---|---|---|---|
| Ocak → Eylül 2025 | +2.74 M | 16.9% | 10.6% | 33.4% | 33.6% |
| Eylül 2025 → Kasım 2026 | +29.86 M | 14.7% | 38.3% | 7.8% | 40.6% |
| Mart → Kasım 2026 | +25.25 M | 14.4% | 40.0% | 7.5% | 40.1% |

- Aylık PR sayısı Ocak 2025'ten Kasım 2026'ya 7.8 kat. En büyük sıçrama Eylül → Ekim 2026: 22.06 M → 31.73 M
  (+44%).
- 2025'teki artışın üçte biri otomasyon botlarından (Dependabot 0.68 M → 1.54 M). 2026'da botların payı düşüyor
  (Kasım 2026'da 11.6%), çünkü insan ve ajan hesaplarının PR'ları çok daha hızlı büyüyor.
- Ajan dalları Kasım 2026'da 4.86 M PR, tüm PR'ların 13.0%'ı. Büyümenin her dönemde yaklaşık 15%'i.
  - `claude/` Ekim 2025'te 0.36%, Kasım 2026'da 8.40%. `codex/` Haziran 2025'te 6.05%, Kasım 2026'da 3.13%.
  - `copilot/` Ocak 2026'da 2.17%, Kasım 2026'da 0.10% (bkz. `notes/copilot_drop.md`).
- Büyümenin en büyük adlandırılmış parçası conventional dallar: Eylül 2025 sonrasındaki artışın 38.3%'ü.
  Artış kısa öneklerde: `feat/` 2.10% → 10.18%, `fix/` 1.49% → 11.04%, `docs/` 0.17% → 3.02%, `chore/` 0.52% →
  2.15% (Eylül 2025 → Kasım 2026). Eski tarz önekler değişmiyor ya da düşüyor: `feature/` 4.35% → 4.50%,
  `bugfix/` 0.14% → 0.09%, `hotfix/` 0.12% → 0.05%.
  Bu öneklerdeki PR'ların ne kadarında AI imzası olduğu aşağıda ("feat/ ve fix/ dallarında AI imzası").

## PR durumu
| | Ocak 2025 | Eylül 2025 | Mayıs 2026 | Kasım 2026 |
|---|---|---|---|---|
| Merge edilmiş | 77.8% | 67.6% | 77.4% | 82.3% |
| Merge edilmiş ve yorumsuz | 52.6% | 46.2% | 48.8% | 52.2% |
| Yorumsuz | 62.1% | 57.7% | 56.3% | 60.9% |
| Onay ya da değişiklik isteği review'u alan | 18.9% | 13.5% | 10.9% | 8.1% |
| Kapatılmış, merge edilmemiş | 16.2% | 23.0% | 15.8% | 10.2% |
| Taslak (draft) | 1.0% | 1.6% | 1.9% | 3.2% |

- PR'lar çoğaldıkça merge oranı düşmüyor, artıyor: Kasım 2026'da 82.3%. En yeni ay daha kısa süre açık kaldığı
  halde en yüksek merge oranı onda.
- Resmi review alan PR payı 18.9%'tan 8.1%'e düşüyor. Resmi review alan PR sayısı artıyor (0.90 M → 3.03 M), ama
  açılan PR'lardan çok daha yavaş.
- Merge oranı Eylül 2025 – Şubat 2026'da düşük (67.6–71.2%), kapatma payı Eylül–Ekim 2025'te yüksek (23.0%, 20.9%). Nedeni bu veriyle
  ayrıştırılamıyor.

## Repo dili
| | Ocak 2025 | Eylül 2025 | Kasım 2026 |
|---|---|---|---|
| TypeScript | 19.3% | 19.3% | 25.1% |
| Python | 12.5% | 13.2% | 19.3% |
| JavaScript | 10.3% | 11.7% | 10.2% |
| Rust | 3.1% | 3.0% | 7.7% |
| Java | 7.3% | 5.9% | 3.0% |
| C# | 4.5% | 3.1% | 2.6% |

- 2026'da TypeScript, Python ve Rust payı artıyor; Java, C#, C++ ve Jupyter Notebook düşüyor.
- Listelenen 12 dilin toplam payı 75.7%'ten 84.3%'e çıkıyor: yeni PR'lar daha az sayıda dile toplanıyor.

## Tuhaflıklar ve sınırlar
- `head:main` ve `head:master` Ekim 2026'da birden düşüyor (`master`: Eylül 553,815 → Ekim 47,738). 17 Aralık'ta
  tekrar sorgulandı, aynı sonuç (47,737). Günlük kırılma 30 Eylül → 1 Ekim 2026 (`head:master` 28–29 Eylül'de
  günde 20–22 bin, 1–2 Ekim'de 1.5–1.6 bin). Aynı günlerde tüm PR'lar (günde 0.91–0.96 M) ve `head:claude/`
  (68–74 bin) düz seyrediyor; `base:master` düşmüyor (Eylül 2.53 M, Ekim 2.78 M). Kırılma yalnız bu iki dal
  sorgusunda; Search API'nin `head:` eşleşmesindeki bir değişiklik olabilir, doğrulanmadı. Toplam büyümeye
  etkisi küçük (−1.4%). Kontrol sorguları: `logs/search_head_master_check.log`.
- Search API sayıları GitHub'ın kendi indeksi; silinmiş repolar ve spam olarak kaldırılan hesaplar sayılmaz.
  Innovation Graph push serisi aynı yönde (bkz. `notes/innovation_graph.md`).
- Ajan dalı öneki alt sınır: Claude Code ve Cursor kullanıcı adına yerel çalıştığında dal adı kullanıcının seçimi.

## feat/ ve fix/ dallarında AI imzası
Kaynak: `tables/search_branch_body.csv`, `logs/search_branch_body.log`. Kod: `ghai.search_branch_body`. 17 Aralık 2026'da
çekildi; 182 sorgunun hiçbiri eksik dönmedi. İmza: PR gövdesinde "Generated with Claude Code", `claude.ai/code` ya da
`claude.com/claude-code`.

| Gövdesinde Claude Code imzası olan PR | Eyl 2025 | Mar 2026 | Tem 2026 | Kas 2026 |
|---|---|---|---|---|
| `feat/` | 1.9% | 20.3% | 32.1% | 29.6% |
| `fix/` | 3.2% | 22.2% | 26.4% | 26.1% |
| `docs/` | 3.8% | 23.1% | 33.4% | 31.7% |
| `chore/` | 1.0% | 13.5% | 25.9% | 30.7% |
| `feature/` | 2.0% | 11.4% | 13.4% | 17.2% |
| Tüm PR'lar | 0.4% | 7.0% | 14.0% | 21.0% |

- Eylül 2025 – Kasım 2026 arasında `feat/` PR'ları 3.64 M arttı; artışın 30.8%'i imzalı. `fix/` için 4.01 M ve 26.8%.
  Tüm PR'larda 29.84 M ve 26.2%.
- Kısa önekler imzayı eski tarz `feature/`'dan daha sık taşıyor (Kasım 2026: 26–32%'ye karşı 17.2%).
- Kalan yaklaşık yüzde 70'in AI ile yazılıp yazılmadığı bilinmiyor.
- **İmza alt sınır ve zamanla değişiyor.** `claude/` dallarında bile imza payı Kasım 2025'te 1.6%, Eylül 2026'da 89.5%, Kasım
  2026'da 32.3%. Aydan aya düz çizgi gibi okunmamalı. Codex imzası 2026'da neredeyse hiç bırakılmadığı için ölçülmedi.
- İmzalı ya da `claude/` dalından açılan PR'lar birlikte Kasım 2026'da tüm PR'ların 26.7%'si.
- Aşağıdaki örneklemde aynı ay için Claude Code payı daha yüksek (29.3%; pencere düzeyinde bootstrap 27.3–31.6). Search API
  21.0% veriyor. Farkın nedeni bulunmadı; raporda Search API değeri alt sınır olarak verilmeli.

## PR örneklemi: PR'ları kim, nereye açıyor?
Kaynak: `tables/search_pr_sample.csv`, `logs/search_pr_sample.log`. Kod: `ghai.search_pr_sample` (seed 411).
Ham PR listesi ve repo/hesap bilgileri `data/search_pr_sample/` altında (git dışı; repo ve hesap adları
tablolara yazılmadı).

Yöntem: her ay için 40 rastgele zaman penceresi; pencere uzunluğu ~60 PR düşecek şekilde aylık toplamdan
hesaplandı. Pencere içindeki PR'ların hepsi alındı (ay başına 2,212–2,503 PR; 6 pencere 100 PR'da kesildi).
Repo ve hesap yaşı, aydaki repo ve hesaplardan rastgele seçilen 250'şerinin REST kaydından, PR açıldığı andaki
yaş olarak hesaplandı (repo yaşı ay başına 266–283, hesap yaşı 263–543 PR üzerinden). Pencereler kısa olduğu
için aynı hesabın art arda açtığı PR'lar aynı pencereye düşebilir; oranların örnekleme hatası basit binom
hatasından büyüktür.

| | Eyl 2024 | Mar 2025 | Eyl 2025 | Mar 2026 | Tem 2026 | Kas 2026 |
|---|---|---|---|---|---|---|
| Bot hesabı açmış | 35.5% | 32.6% | 44.8% | 37.4% | 26.6% | 15.6% |
| Açan kişi repo sahibi (OWNER) | 21.2% | 24.6% | 24.5% | 33.2% | 41.7% | 50.8% |
| Açan kişi CONTRIBUTOR | 45.9% | 36.4% | 32.7% | 33.9% | 28.9% | 28.0% |
| Gövdede AI aracı izi | 0.0% | 0.1% | 4.9% | 11.8% | 18.5% | 31.0% |
| ... bunun Claude Code izi | 0.0% | 0.0% | 0.3% | 6.9% | 15.3% | 29.3% |
| ... Codex izi | 0.0% | 0.0% | 4.0% | 3.6% | 0.8% | 0.0% |
| Conventional başlık (`feat:`, `fix(x):` ...) | 19.9% | 17.3% | 17.4% | 28.0% | 38.0% | 38.1% |
| Merge edilmiş | 71.8% | 77.3% | 66.0% | 74.0% | 78.9% | 80.6% |
| ... 1 dakika içinde | 22.6% | 32.5% | 29.2% | 30.7% | 25.7% | 14.7% |
| ... 1 gün içinde | 57.6% | 64.7% | 55.8% | 63.7% | 70.1% | 74.1% |
| Repo yaşı medyanı (gün) | 448 | 550 | 266 | 123 | 124 | 84 |
| Repo ≤ 30 günlük | 23.0% | 20.9% | 26.7% | 27.6% | 31.5% | 32.6% |
| Repo ≤ 1 yıllık | 47.7% | 43.6% | 55.6% | 68.4% | 67.8% | 75.2% |
| Hesap ≤ 1 yıllık | 13.3% | 16.7% | 16.0% | 10.7% | 7.6% | 17.1% |
| Fork repoya | 7.8% | 16.0% | 20.7% | 12.5% | 11.2% | 3.9% |

- Gövde izi: "Generated with Claude Code" ve `claude.ai/code` bağlantısı (Claude Code), `chatgpt.com/codex`
  (Codex), `cursor.com` (Cursor), `app.devin.ai` (Devin). Kelime olarak "copilot" çok genel olduğu için "AI aracı
  izi" toplamına girmedi.
- Kasım 2026'da örneklemdeki PR'ların 31.0%'ının gövdesinde bir AI aracının izi var; 29.3%'ü Claude Code.
  Aynı ay `claude/` dalı tüm PR'ların 8.4%'ü: Claude Code PR'larının çoğu `claude/` dalından açılmıyor. Dal
  öneki Claude Code için alt sınır.
- PR'lar giderek kişinin kendi reposuna açılıyor: repo sahibinin açtığı PR payı 21.2%'den 50.8%'e çıkıyor,
  CONTRIBUTOR payı 45.9%'dan 28.0%'e iniyor. Fork'a açılan PR payı Kasım 2026'da 3.9%.
- PR açılan repolar gençleşiyor: PR anındaki repo yaşı medyanı 448 günden 84 güne iniyor; Kasım 2026'da PR'ların
  75.2%'si en fazla bir yıllık bir repoya açılmış.
- Hesaplar gençleşmiyor: en fazla bir yıllık hesapların payı 7.6–17.1% arasında, yön yok. Büyümeyi yeni
  hesaplardan çok mevcut hesaplar getiriyor.
- Bot payı 2025'te 45%'e kadar çıkıyor, Kasım 2026'da 15.6%'ya iniyor (bileşim sorgularıyla aynı yön).
- 1 dakika içinde merge payının düşmesi bot payının düşmesiyle birlikte; 1 gün içinde merge payı 57.6%'dan
  74.1%'e çıkıyor.
- Eylül 2025'te incelenen hesapların 11.2%'si artık yok (REST 404); diğer aylarda 0%. Silinmiş ya da kapatılmış
  hesaplar; nedeni doğrulanmadı.
- `FIRST_TIME_CONTRIBUTOR` ve `FIRST_TIMER` değerleri Search API sonuçlarında hiç görülmedi; bu yüzden ilk katkı
  payı bu veriyle ölçülemiyor.

## Özet
2026 patlaması büyük ölçüde mevcut hesapların yeni ve kendi repolarına açtığı, çoğu hızla ve yorumsuz merge
edilen PR'lardan oluşuyor. Kasım 2026'da bu PR'ların en az 31%'inde bir AI ajanının imzası var. Bot hesaplarının
payı aynı dönemde düşüyor. Bu bir eşzamanlılık; ajanların patlamaya katkısı imzasız PR'lar nedeniyle ölçülenden
büyük olabilir, ama bu veriyle ayrıştırılamıyor.
