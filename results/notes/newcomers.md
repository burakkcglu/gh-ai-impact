# PR açanların repoyla ilişkisi (author_association), GH Archive Ocak 2021 – Eylül 2025

Kaynak: `tables/newcomers_monthly.csv`. Kod: `ghai.newcomers` (ara veri `data/parquet/pr_assoc`, git dışı;
`logs/newcomers_extract.log`).

## Planlanan ölçü yapılamadı
- GitHub API'de `author_association` FIRST_TIMER ve FIRST_TIME_CONTRIBUTOR değerlerini de alabilir, ama GH Archive'da
  (Events API) yalnız NONE, CONTRIBUTOR, OWNER, COLLABORATOR, MEMBER görülüyor (2.95 milyon açılış olayı, 2021–2025).
  İlk katkılar NONE içinde kalıyor. "İlk kez katkı yapanların payı" bu veriyle doğrudan ölçülemiyor.
- Kapanış olaylarındaki değer merge sonrasında değişebileceği için yalnız açılış (opened) olayları kullanıldı.

## Bulgular (açılış olayları, yıllık)
İnsan hesaplarının açtığı PR'lar (ajan dal öneki olmayan):

| Yıl | Açılan | NONE | CONTRIBUTOR | OWNER | COLLABORATOR | MEMBER |
|---|---|---|---|---|---|---|
| 2021 | 291,789 | 13.7% | 26.9% | 28.7% | 18.9% | 11.8% |
| 2023 | 410,496 | 11.8% | 26.2% | 31.5% | 20.5% | 10.0% |
| 2025 (Oca–Eyl) | 291,434 | 10.0% | 24.5% | 36.6% | 20.0% | 9.0% |

- Repo sahibinin kendi reposuna açtığı PR'ların payı 28.7%'den 36.6%'ya çıkıyor; repoyla ilişkisi olmayan
  hesapların (NONE) payı 13.7%'den 10.0%'a düşüyor.
- Kullanıcı hesabıyla ajan dalından (`codex/`, `copilot/`, ...) açılan 9,722 PR'ın (2025) 93.0%'ı OWNER.
  Ajan hesaplarının (Copilot vb.) açtığı PR'larda değer NONE ya da CONTRIBUTOR.
- Yorum: dışarıdan katkı artışı görülmüyor; sahibin kendi reposunda PR açması artıyor. Ajan dalı PR'ları bu
  artışa katkı veriyor, ama artış 2023'te, ajanlardan önce başlıyor. Neden ilişkisi kurulmuyor.
