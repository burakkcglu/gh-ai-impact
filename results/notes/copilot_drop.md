# Copilot ajan PR'larındaki 2026 düşüşü

Kaynak:
- `tables/search_branch_prs.csv` (Search API, `head:<önek>`; `ghai.search_branches`, `logs/search_branches.log`)
- `tables/search_agent_share.csv` (Search API, ajan hesapları ve tüm PR'lar; önceki çalışma)
- `tables/ext_branch_counts.csv` (GH Archive uzatma örneklemi, push ve PR dal önekleri; `ghai.ext_branches`)
- `logs/copilot_head_author.log`, `logs/copilot_commit_search.log` (`scripts/probes/`)
- Figür: `figures/fig_copilot_drop.pdf`. Veri 2026-12-16'da çekildi.

## Düşüş
Copilot hesabının (`app/copilot-swe-agent`) açtığı PR'lar: Mart 2026'da 309,812, Haziran'da 65,854, Kasım'da 18,654.
Aynı dönemde tüm açılan PR'lar 12.1 milyondan 37.4 milyona çıkıyor.

## Hipotezler
**(a) Hesap kimliği değişti, PR'lar artık kullanıcı hesabıyla açılıyor: kısmen, ve yalnız Kasım 2026'da.**
- `copilot/` dalından açılan PR'ların Copilot hesabından açılmayanların payı Mart 2026'ya kadar 1–2%, Nisan–Ekim
  3–7%, Kasım 2026'da 59.8% (23,206 / 38,837).
- Kullanıcı hesabıyla açılan bu PR'larda commit'lerin yazarı kullanıcı; mesajlarda
  `Co-authored-by: copilot-swe-agent[bot]` satırı var (5 örnek PR'ın 3'ünde).
- Kasım'daki hesap tabanlı düşüşün (Ekim 56,970 → Kasım 15,631) çoğu bu değişiklikten. Mart–Haziran düşüşü değil.
- GitHub changelog 2026-06-18: `author:` aramaları Copilot'un kullanıcı adına açtığı PR'ları da kapsıyor
  (REST/GraphQL'de 2026-07-16). PR'ın yazar alanının değiştiğini söylemiyor; Kasım'daki değişikliğin duyurusu bulunamadı.

**(b) Dal sinyali de düşüyor mu: evet. Düşüş gerçek.**
- `copilot/` dalından açılan tüm PR'lar (hesaptan bağımsız): Mart 2026 314,199, Nisan 239,887, Mayıs 152,725,
  Haziran 68,271, Haziran–Ekim 61–69 bin, Kasım 38,837.
- GH Archive'dan bağımsız kontrol: push'ların `copilot/` dallarına giden payı Ekim 2025 – Nisan 2026 arasında
  0.35–0.61%, Mayıs 0.26%, Haziran 0.08%, Ağustos 0.03%. (2026'da GH Archive olayların bir kısmını kaçırıyor;
  burada oran kullanılıyor.)

**(c) Toplam PR'lar büyüdüğü için yalnız pay mı düştü: hayır.** Mutlak sayı da 4.6 kat düştü (Mart → Haziran, dal sayısı).

**(d) Başka araçlara geçiş: aynı dönemde diğer ajan dalları büyüyor.**
| Dal öneki | Mart 2026 | Haziran 2026 | Kasım 2026 |
|---|---|---|---|
| `claude/` | 410,959 | 722,698 | 3,142,327 |
| `codex/` | 465,765 | 492,564 | 1,169,678 |
| `cursor/` | 25,699 | 92,613 | 423,336 |
| `copilot/` | 314,199 | 68,271 | 38,837 |
| `devin/` | 14,988 | 37,989 | 89,455 |
Tüm PR'lar içinde `claude/` payı Mart'ta 3.4%, Kasım'da 8.4%. Bu, kullanıcıların araç değiştirdiğini göstermez
(hesap düzeyinde izlenmedi); yalnız toplam ajan PR'larının düşmediğini gösterir.

**(e) Zamanlama: Copilot plan değişiklikleriyle örtüşüyor (neden olarak doğrulanmadı).**
- GitHub blog 2026-04-27: "Last week, we also rolled out temporary changes to Copilot Individual plans, including
  Free, Pro, Pro+, and Student, and paused self-serve Copilot Business plan purchases" ("reliability and performance
  measures"). 1 Haziran 2026'dan itibaren kullanım bazlı faturalama (GitHub AI Credits); kredisi bitenin daha ucuz
  modele düşmesi kaldırıldı.
- GitHub changelog 2026-06-01: "New user sign-ups remain paused for Copilot Student, Pro, Pro+, and Max plans."
- Düşüş Nisan'da başlıyor ve Haziran'da duruyor; Haziran–Ekim düz. Bu değişikliklerin ajan kullanımını ne kadar
  etkilediğini veri göstermiyor; raporda zamanlama örtüşmesi olarak yazılmalı.

## Sonuç
Copilot ajan PR'larındaki Nisan–Haziran 2026 düşüşü bir ölçüm hatası değil: dal sinyali ve GH Archive push payı da
aynı düşüşü gösteriyor. Kasım 2026'daki ek düşüşün çoğu, PR'ların kullanıcı hesabıyla açılmaya başlamasından.
Hesap tabanlı ölçüm Kasım 2026'dan itibaren Copilot ajanını eksik sayar; `copilot/` dal öneki kullanılmalı.

## Sınırlar
- Search API bugünkü durumu gösterir: silinen repolar ve hesaplar sayılmaz.
- `head:` öneki ajan dışı dalları da yakalayabilir (ör. bir insanın `copilot/` adlı dalı); Mart 2026'da `copilot/`
  PR'larının 98.4%'ü Copilot hesabından olduğu için bu pay küçük.
- Commit araması (`author-name:Copilot`, günlük) düşüşle aynı yönde (11 Mart 21,272, 11 Kasım 3,599), ama Mart
  sorgusu "incomplete" döndü ve bir sorgu cevap vermedi; kanıt olarak kullanılmıyor.
