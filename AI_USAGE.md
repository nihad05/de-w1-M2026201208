# Süni intellektdən istifadə

İstifadə olunan alət: **Claude Code** (Anthropic), terminalda.

## Harada və necə

- **Tapşırığın oxunması və plan:** PDF-dəki tələbləri addımlara (mühit → data → generator → formatlar → üç üsul → hesabat) bölmək üçün.
- **Kod:** `src/common.py`, `src/stream_agg.py`, `src/formats.py`, `src/three_ways.py` AI köməyi ilə yazılıb. `src/gen_w1.py` müəllimin generatorudur, dəyişdirilməyib.
- **Ölçmələr:** bütün skriptlər mənim kompüterimdə (Apple M3) işə salınıb; hesabatdakı rəqəmlər `results/` qovluğundakı çıxışlardan götürülüb, əl ilə yazılmayıb.
- **Mətnlər:** `REPORT.md` və `DECISIONS.md` AI ilə birgə, öz ölçmə nəticələrimə əsasən yazılıb.

## Özüm yoxladıqlarım və izah edə bildiklərim

- Niyə 2 959 sətir `float()`-a çevrilmir (generatorda `rnd.random() < 0.003` olanda `.` → `,`), və niyə onları atmaq cəmi 95 503.01 azaldır.
- Niyə `"Bakı, Nərimanov"` sütunları sürüşdürmür (CSV quoting).
- Niyə sentlərlə toplanır (float cəmi `32001582.539999995` vs `32001582.54`).
- Niyə tracemalloc DuckDB-nin yaddaşını görmür və RSS-in ayrıca alt-prosesdə ölçülməsi.
- Niyə Parquet JSONL-dən 21 dəfə kiçikdir (sütunlu saxlama, dictionary encoding, sıxışdırma).
