# Ekip etiketlemesi: AI sinyalleri ne kadar doğru

Kaynak: `tables/label_team_precision.csv`, `tables/label_team_agreement.csv`. Kod: `ghai.label_sheet make` / `score`.
Etiket dosyaları `data/labels/` altında, git dışı.

## Yöntem
- Örnek GH Archive örnekleminden (Ocak 2021 – Eylül 2025), dört kural türü × araç katmanından rastgele, repo başına en
  çok bir satır: commit trailer'ı (`trailer`), commit yazarı bir araç hesabı (`author`), insan hesabının açtığı PR'da
  araç dal öneki (`branch`), PR'ı açan ajan hesabı (`login`). Ayrıca hiçbir kurala takılmayan 14 commit ve 10 PR
  (Haziran 2025 sonrası).
- 149 satır, üç ekip üyesi. 30 satırı üçü de etiketledi, kalan satırları ayrı ayrı. Etiketçiler hangi kuralın satırı
  yakaladığını görmedi; her satırda commit/PR sayfasının linki vardı.
- Değerler: 1 = AI aracı kullanıldığına dair açık iz, 0 = yok ya da iz yanıltıcı, ? = karar verilemedi. Ortak satırlarda
  çoğunluk oyu kullanıldı; 30 satırın hiçbirinde eşitlik çıkmadı.
- Oran = 1 / (1 + 0); belirsizler paydadan çıkar. Aralıklar Wilson %95.
- `population`: katmanın örneklemdeki satır sayısı. Nadir araçlar örnekte fazla temsil edildiği için `weighted` satırı
  araç oranlarını bu sayılarla tartar.

## Sonuç
| Kural | Etiketlenen | AI | Değil | ? | Oran (%95 aralık) | Ağırlıklı |
|---|---|---|---|---|---|---|
| Commit trailer'ı | 60 | 50 | 6 | 4 | 89.3% (78.5–95.0) | 98.0% |
| Commit yazarı araç hesabı | 18 | 16 | 0 | 2 | 100% (80.6–100) | 100% |
| Dal öneki (insan hesabı) | 32 | 28 | 4 | 0 | 87.5% (71.9–95.0) | 91.0% |
| Ajan hesabı PR açmış | 15 | 15 | 0 | 0 | 100% (79.6–100) | 100% |
| İşaretsiz commit | 14 | 0 | 14 | 0 | 0% (0–21.5) | |
| İşaretsiz PR | 10 | 1 | 9 | 0 | 10% (1.8–40.4) | |

- Yanlış pozitifler küçük araçlarda: aider trailer'ı 5 kararın 2'si AI, Jules trailer'ı 4'ün 2'si, Devin trailer'ı 5'in
  4'ü. Bu üç araç trailer popülasyonunun %4.6'sı (686 / 14,743). Claude (14/14), Copilot (10/10), Cursor (8/8),
  Gemini (6/6) ve Codex (4/4) trailer'larında yanlış pozitif yok.
- Dal öneklerinde: `codex/` 12'nin 11'i, `cursor/` 8'in 7'si, `claude/` 6'nın 5'i, `devin/` 2'nin 1'i, `copilot/` 4'ün 4'ü.
- Ana serilerin dayandığı sinyaller (Claude trailer'ı, ajan hesapları, `codex/` dalı) bu örnekte neredeyse hep doğru çıktı (14/14, 15/15, 11/12). Seriler
  yanlış pozitif yüzünden şişmiyor; asıl sınır kaçırılan kullanım (`notes/recall.md`).
- İşaretsiz 10 PR'ın 1'inde AI izi var. Örnek küçük, aralık geniş (1.8–40.4%); kaçırma oranı için yalnız "sıfır değil"
  denebilir.

## Araç doğruluğu
- Kuralın gösterdiği araç, AI denen satırların çoğunda etiketçinin seçtiği araçla aynı (`tool_correct`).
- Uyuşmazlıklar adlandırmadan: AI denen aider satırları "gemini" diye işaretlendi (üç etiketçi, 4 etiket) (aider Gemini modeliyle
  kullanılmış olabilir: araç ile model karışıyor). Lovable'ın bot hesabı `gpt-engineer-app` olduğu için bu satırlar
  "chatgpt" ya da "codex" diye etiketlendi.
- Skorlamada iki düzeltme: aracı `diger` seçip adını nota yazan satırlarda nottaki ad alındı; "Google-labs" notu Jules
  sayıldı (Jules bir Google Labs aracı, hesabı `google-labs-jules[bot]`).

## Etiketçi uyumu (ortak 30 satır)
| Çift | Uyum | Cohen κ |
|---|---|---|
| 1–2 | 90.0% | 0.72 |
| 1–3 | 83.3% | 0.53 |
| 2–3 | 93.3% | 0.83 |

- 30 satırın 25'inde üç etiketçi aynı değeri verdi.

## Sınırlar
- Katman başına 2–16 satır; araç bazında oranlar kaba. Kural türü düzeyindeki oranlar raporlanmalı.
- Örnek Eylül 2025'te biter; 2026 Search API sorgularındaki imzalar (PR gövdesi, dal adları) burada etiketlenmedi.
- Daha önce kullanıcının etiketlediği 25 satır (`tables/label_short_summary.csv`) ayrı bir örnek; birleştirilmedi.
  Orada dal öneki 5'in 2'si, burada 32'nin 28'i AI çıktı.
