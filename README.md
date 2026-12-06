# de-w1-M2026201208 — Həftə 1: Mühit, formatlar və böyük fayllar

Tələbə ID: **M2026201208** (generatora rəqəm hissəsi verilir: `2026201208`, çünki `gen_w1.py` ID-ni `int()` ilə oxuyur).

## Quraşdırma

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Data

```bash
mkdir -p data && cd data
python ../src/gen_w1.py 2026201208
```

Data faylları (`data/`, `*.csv`, `*.jsonl`, `*.parquet`) `.gitignore`-dadır və repoya yüklənmir.
