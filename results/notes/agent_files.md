# AI ajan talimat dosyaları (AGENTS.md, CLAUDE.md ve diğerleri)

Kaynak: `tables/agent_files_repos.csv`, `tables/agent_files_adoption.csv`, `figures/fig_agent_files.pdf`.
Kod: `ghai.agent_files` (ayarlar `configs/agent_files.yaml`). Veri 2026-12-15/16'da GitHub API'den çekildi.

## Yöntem
- **Örneklem 1, aktif repolar:** GH Archive örnekleminde Eylül 2025'te insan hesabının PR açtığı 16,049 repodan
  rastgele 3,000 (tohum 411). 421'i bugün erişilemiyor (silinmiş ya da gizli); 1'i boş. Kalan **2,578**.
- **Örneklem 2, popüler repolar:** Search API, `stars:>=1000 pushed:>=2026-09-01`, en çok yıldızlı **1,000**.
  İki örneklemde ortak 33 repo var.
- Her repo için varsayılan dalın tam dosya listesi (REST `git/trees/HEAD?recursive=1`), alt klasörler dahil.
- Kök dizindeki yollar için commit geçmişi (GraphQL `history`): bugün silinmiş ama bir zaman eklenmiş dosyaları da bulur.
- Her repo ve dosya türü için en sığ 3 yolun ve geçmişi olan kök yolunun ilk commit tarihi (REST `commits?path=`,
  son sayfa; committer date). Bir repo, ilk dosyanın eklendiği aydan itibaren "dosyası var" sayılır (kümülatif).
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` büyük harf duyarlı eşleşir. Küçük harfli `claude.md`, `agents.md`,
  `gemini.md` çoğunlukla dokümantasyon sayfası (örn. `docs/integrations/claude.md`). Bu kural AGENTS.md'li repo
  sayısını 843'ten 836'ya, CLAUDE.md'yi 588'den 580'e, GEMINI.md'yi 71'den 56'ya indirdi.

## Bulgular (Aralık 2026, dosyayı en az bir kez eklemiş repoların payı)
| Dosya | Aktif (n = 2,578) | Popüler (n = 1,000) |
|---|---|---|
| Herhangi biri | 23.2% | 54.9% |
| AGENTS.md | 15.8% | 47.0% |
| CLAUDE.md | 14.0% | 36.5% |
| copilot-instructions.md | 5.2% | 11.2% |
| .cursor/rules/ | 2.5% | 6.3% |
| GEMINI.md | 1.4% | 3.5% |
| .cursorrules | 0.6% | 2.5% |

Herhangi bir dosya, zaman içinde (aktif / popüler): Şubat 2025 0.2% / 1.2%, Temmuz 2025 4.0% / 9.6%,
Aralık 2025 10.3% / 20.7%, Haziran 2026 18.8% / 43.8%, Aralık 2026 23.2% / 54.9%.

- CLAUDE.md hiçbir repoda Claude Code önizlemesinden (2025-02-24) önce eklenmemiş.
- 28 repoda AGENTS.md Ağustos 2025'ten önce eklenmiş; 14'ü Mayıs 2025 (örn. `openai/codex` 2025-05-11).
  Codex bu dosya adını açık format duyurusundan önce kullanıyordu.
- AGENTS.md, CLAUDE.md'yi geçiyor: aktif örneklemde Eylül 2026'da (13.2% vs 12.8%), popülerde Nisan 2026'dan
  itibaren kalıcı olarak (26.1% vs 24.8%; Aralık 2025 – Mart 2026 arası ikisi birbirine çok yakın).
- copilot-instructions.md ve .cursor/rules/ 2026'da yavaş artıyor.
- Alt klasör taraması: 71 repoda dosya yalnız alt klasörlerde (kökte yok). Kök geçmişi: 46 repoda dosya
  bir zaman eklenmiş ama bugün yok. Bu iki grup, en az bir dosyası olan 1,125 reponun %10'u.

## Sınırlar
- Yalnız varsayılan dal. Alt klasörden silinmiş dosyalar ve yeniden adlandırmalar görülmez.
- 41 repoda dosya listesi kesik (100k+ dosya): bunlarda yalnız kök geçmişi ve listelenen kısım kullanıldı.
- Silinmiş/gizlenmiş 421 aktif repo (%14) dışarıda: bu repolar ortalamada daha küçük ve kısa ömürlü olabilir,
  bu yüzden aktif örneklemdeki pay muhtemelen biraz yüksek tahmin.
- Bir dosyanın varlığı AI aracının kullanıldığını gösterir, ne kadar kod yazdığını göstermez. Dosya, aracı
  kullanmayanlar için de eklenmiş olabilir (örn. katkıcılara yönelik).
- Milestone tarihleri: Claude Code önizlemesi 2025-02-24 (anthropic.com/news/claude-3-7-sonnet). AGENTS.md
  açık formatı "Ağustos 2025" (openai.com/index/agentic-ai-foundation, 2025-12-09; gün belirtilmemiş).

## Araçların birlikte kullanımı
Kaynak: `tables/agent_files_cooccurrence.csv`, `agent_files_combos.csv`, `agent_files_order.csv`,
`tables/trailer_couse.csv`, `logs/tool_couse_files.log`, `logs/tool_couse_trailers.log`. Kod: `ghai.tool_couse files/trailers`.
Bir dosya türü, repoda bugün varsa ya da bir zaman eklendiyse "var" sayıldı. Araç düzeyinde `.cursorrules` ve
`.cursor/rules/` tek araç (Cursor); AGENTS.md ayrı bir "araç" sayıldı (Codex ve diğerleri okuyor).

**Talimat dosyaları (en az bir dosyası olan repolar):**
| | Aktif (n = 597) | Popüler (n = 549) |
|---|---|---|
| 1 araç | 49.2% | 35.3% |
| 2 araç | 35.8% | 43.2% |
| 3+ araç | 14.9% | 21.5% |
| En sık: AGENTS.md + CLAUDE.md (yalnız bu ikisi) | 25.0% | 35.5% |
| Yalnız AGENTS.md | 21.9% | 23.5% |
| Yalnız CLAUDE.md | 17.1% | 7.3% |

- CLAUDE.md'si olan repoların 64.4%'ünde (aktif) / 85.2%'sinde (popüler) AGENTS.md de var.
  AGENTS.md'si olanların 57.2% / 66.2%'sinde CLAUDE.md var.
- Küçük araçların dosyaları neredeyse hep başka bir dosyayla birlikte: `.cursorrules`'lu repoların 81% / 92%'sinde
  CLAUDE.md, GEMINI.md'li repoların 69% / 94%'ünde AGENTS.md var (küçük n: 16–35 repo).
- CLAUDE.md ve AGENTS.md ikisi de olan repolarda (233 / 311) sıra: CLAUDE.md önce 35.2% / 36.3%, AGENTS.md önce
  26.2% / 29.9%, aynı gün 38.6% / 33.8%. Önce eklenen ile sonraki arasında medyan 97 gün (CLAUDE.md önce) ve
  65–69 gün (AGENTS.md önce).
- CLAUDE.md önce eklenip bugün CLAUDE.md'nin olmadığı repolar: 17.1% / 26.6% (AGENTS.md'ye geçiş adayları).
  Ters yönde (AGENTS.md önce eklenip silinmiş) 4.9% / 0%.
- CLAUDE.md'yi 2025 Q3'te ekleyen repoların bugün 52.7% / 81.0%'inde AGENTS.md de var; 2026 Q1'de ekleyenlerde
  73.7% / 84.7%. Yeni eklenen CLAUDE.md'ler giderek daha sık AGENTS.md ile birlikte.

**GH Archive, Haziran – Eylül 2025 (commit trailer'ı, ajan yazar adı, PR dal öneki ya da ajan hesabı):**
- AI izi olan 14,923 repodan 220'sinde (1.5%) iki, 10'unda üç ya da daha fazla araç görülüyor.
- En sık ikili: Claude + Copilot (49 repo), Codex + Copilot (26), Copilot + Gemini (25), Claude + Codex (16).
- Bu ölçü yalnız 4 aydaki 24 saatlik pencerede görülen olaylara dayanıyor; gerçek birliktelik daha yüksek.
  Talimat dosyalarıyla (yukarıda) karşılaştırılmamalı.
- İlk koşuda `aider + gemini` 15 repo çıktı: Gemini regex'i aider'ın `Co-authored-by: aider (gemini/…)` satırlarını
  dışlamıyordu (regex hatası, `configs/ai_signatures.yaml`'da düzeltildi, bkz. `notes/recall.md`). Burada Gemini
  güncel regex'le yeniden süzüldü.

Sınır: bir dosyanın varlığı aracın kullanıldığını gösterir, ne sıklıkta kullanıldığını göstermez. Birden çok dosya
aynı içeriğe sembolik bağ ya da kopya olabilir (ör. CLAUDE.md → AGENTS.md); bu ayrılmadı.
