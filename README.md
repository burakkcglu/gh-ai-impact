# gh-ai-impact
ITU YZV411E Big Data Analytics dönem projesi. AI kodlama araçlarının çıkış tarihleri civarında
public GitHub aktivitesi nasıl değişti? Veri: [GH Archive](https://www.gharchive.org/). Çalışma betimseldir.

## Kurulum
Gerekenler: Python 3.14, Java 17, en az 80 GB boş disk.
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
scripts/00_check_env.sh
```

## Yapı
- `configs/`: örnekleme, AI imzaları, bot listeleri, milestone'lar
- `src/ghai/`: pipeline modülleri
- `scripts/`: numaralı çalıştırma adımları
- `results/`: tablolar, figürler, benchmark'lar, loglar (`results/README.md` kaynak eşlemesi)
- `report/`: raporlar
- `data/`, `repos_control/`: git'e girmez
