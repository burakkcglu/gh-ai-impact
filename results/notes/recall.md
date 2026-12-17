# AI imza regex'lerinin yakalama oranı (recall)

Kaynak: `tables/recall_aidev.csv`, `recall_gharchive.csv`, `recall_author_names.csv`. Kod: `ghai.recall`
(regex'ler `configs/ai_signatures.yaml`, Spark `rlike` ile aynı desenler Python `re` ile).

## Doğruluk kümeleri
- **AIDev-pop:** ajan PR'larının commit'leri (2024 Q4 – 2026 Q1, tam mesaj ve yazar adı; 1.52 milyon farklı commit).
  PR'ı ajan açtı ama commit'lerin bir kısmını insanlar eklemiş olabilir; "ajanın kendi yazar adıyla" satırı
  ajanın kendi commit'leri.
- **GH Archive:** Haziran–Eylül 2025, ajan dallarına push edilen farklı commit'ler (codex/, copilot/, claude/,
  cursor/, devin/). Dala insan da push edebilir.
- Sinyaller: **trailer** = commit mesajı regex'lerinden herhangi biri (ana serideki `trailer_pct`); **aynı araç** =
  ajanın kendi aracının regex'i; **yazar** = yazar adı listesi (`trailer_or_author_pct`); **ikisinden biri**.

## AIDev-pop
| Ajan | Commit | Trailer | Aynı araç | Yazar adı | İkisinden biri |
|---|---|---|---|---|---|
| Claude Code | 792,814 | 60.5% | 59.9% | 1.6% | 61.2% |
| Copilot | 452,126 | 2.4% | 2.0% | 74.9% | 76.7% |
| Cursor | 55,379 | 3.0% | 1.4% | 64.7% | 67.0% |
| Jules | 9,429 | 4.5% | 0.6% | 62.0% | 66.0% |
| Codex | 164,327 | 3.6% | 0.4% | 0.6% | 4.1% |
| Devin | 43,759 | 1.2% | 0.4% | 0.4% | 1.5% |

- Claude Code trailer'ı çeyrekler içinde artıyor: 2025 Q1 32.6%, Q2 47.6%, Q3 46.8%, Q4 57.3%, 2026 Q1 63.2%.
- Copilot, Cursor ve Jules commit'leri araç adını mesajda değil yazar adında taşıyor (copilot-swe-agent[bot],
  Cursor Agent, google-labs-jules[bot]).
- Codex commit'lerinde ne trailer ne araç yazar adı var. Codex yalnız dal önekiyle (codex/) görülebilir.
- Devin commit'lerinin yazar adı "Devin AI" (33,730 commit); yazar listemizde yalnız `devin-ai-integration[bot]`
  var. GH Archive'da 2025'te "Devin AI" yazarlı farklı commit ayda 29–242. Eylül 2025'teki 4,194 trailer'lı commit'e
  göre etkisi küçük; liste değiştirilmedi.

## GH Archive, ajan dalları (Haziran–Eylül 2025)
| Dal | Commit | Trailer | Yazar adı | İkisinden biri |
|---|---|---|---|---|
| codex/ | 10,684 | 0.3% | 0.1% | 0.4% |
| copilot/ | 4,014 | 1.2% | 86.9% | 88.1% |
| cursor/ | 1,516 | 1.7% | 86.2% | 87.5% |
| devin/ | 246 | 0.4% | 0.0% | 0.4% |
| claude/ | 155 | 21.9% | 40.7% | 56.1% |

## Sonuç (rapor için)
- Ana seri (`trailer_pct`) büyük ölçüde Claude Code'u ölçüyor: Claude Code commit'lerinin ~60%'ını yakalıyor,
  diğer ajanlarınkinin 5%'inden azını.
- Yazar adı eklenince Copilot, Cursor ve Jules için recall 66–88%'e çıkıyor; Codex ve Devin için 5%'in altında kalıyor.
- Codex en çok PR açan ajanlardan biri (`notes/copilot_drop.md`) ama commit sinyallerinde neredeyse görünmüyor.
  Bu yüzden commit tabanlı paylar alt sınır; ajan kullanımının büyüklüğü için PR dal öneki daha iyi ölçü.
- Recall yalnız ajan işlerinde ölçüldü. Sohbet asistanı veya editör içi tamamlamayla yazılan kodda imza yok;
  bu kısmın recall'u ölçülemez (pratikte sıfır).

## Bilinen hata: Gemini regex'i aider satırlarını sayıyordu (2026-12-16'da bulundu)
- Eski kalıp `^\s*co-authored-by:\s*(?!aider\b)…\bgemini\b`. `\s*` geri sarınca dışlama boşluktan önceki konumda
  denetleniyor ve `Co-authored-by: aider (gemini/gemini-2.5-pro)` satırı Gemini olarak eşleşiyordu.
- Etki (ETL çıktısı `data/parquet/commits`): `ai_gemini` = 494 commit, bunun 100'ü aider satırı (hepsi 2025).
  Bu 100 commit `ai_aider` olarak da işaretli; `ai_any`, `trailer`, `trailer_pct` değişmez. Yalnız araç başına
  `monthly_ai.csv` `trailer_gemini` sütunu fazla: toplam 341 distinct commit, doğrusu 241 (100'ü aider).
  Raporda Gemini commit sayısı kullanılmadı.
- Düzeltme: `configs/ai_signatures.yaml`, `co-authored-by:(?!\s*aider\b)…`. 2026-12-17'de
  `ghai.aggregate` yeniden koşuldu (bayrakları mesajdan üretir): `trailer_gemini` toplamı artık 241. ETL çıktısı eski;
  `ghai.tool_couse trailers` Gemini'yi güncel kalıpla yeniden süzüyor.
