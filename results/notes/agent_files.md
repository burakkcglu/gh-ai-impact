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
