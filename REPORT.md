# Hesabat — Həftə 1 (ID M2026201208)

Kompüter: Apple M3, 8 GB RAM, macOS 26.5, Python 3.9.6 (pandas 2.3.3, pyarrow 21.0.0, duckdb 1.4.5).
Generator: `python src/gen_w1.py 2026201208` (`int()` hərf qəbul etmədiyi üçün `M` prefiksi atılıb).

## Data

`sales_2026201208.csv`: **966 152 data sətri** (+1 başlıq, `wc -l` = 966 153), **40.41 MB** (42 372 786 bayt, `du -h` = 41M).
6 kateqoriya: avto, elektronika, kosmetika, mebel, oyuncaq, ərzaq; 4 mağaza. Ümumi məbləğ: **32 001 582.54**.

## (a) Hansı format ən səmərəlidir

| Format | Ölçü (MB) | Yazma (s) | Tam oxunma (s) | Yalnız amount (s) |
|---|---:|---:|---:|---:|
| CSV | 40.41 | — | 0.037 | 0.016 |
| JSON Lines | 97.99 | 1.605 | 0.101 | 0.093 |
| Parquet (snappy) | 7.45 | 0.088 | 0.016 | 0.002 |
| Parquet (zstd) | **4.59** | **0.083** | **0.015** | 0.003 |

Hər müddət 1 isinmə + 3 ölçmənin ortasıdır (`results/formats.md`). Mənim datamda **Parquet (zstd)** ən səmərəlidir:
CSV-dən 8.8 dəfə, JSONL-dən 21.3 dəfə kiçikdir, snappy-dən də 38% kiçikdir, oxunma isə praktik olaraq eynidir (0.015 vs 0.016 s).
Yalnız `amount` oxunanda Parquet 0.002–0.003 s, JSONL isə 0.093 s — JSONL-də sütun seçmək üçün yenə bütün faylı parse etmək lazımdır.
JSONL CSV-dən 2.4 dəfə böyükdür, çünki hər sətirdə açar adları (`"category":`, `"store":` ...) təkrarlanır;
Parquet isə sütun-sütun saxlayır: `category` sütunu (6 dəyər) zstd ilə cəmi 342 035 bayt, `store` 243 615 bayt tutur (dictionary encoding).

## (b) `store` sütunundakı vergül

`Bakı, Nərimanov` CSV-də dırnaq içində yazılıb: `8,kosmetika,"Bakı, Nərimanov",31.62,2026-03-24`.
Python `csv.writer` (QUOTE_MINIMAL) ayırıcı simvolu olan sahəni avtomatik `"..."` ilə əhatə edir, oxuyan tərəf (`csv.reader`, pandas, DuckDB, pyarrow) isə dırnaq içindəki vergülü ayırıcı saymır. Ona görə sütunlar sürüşməyib — 4 mağaza adı bütün üsullarda düzgün qruplaşdı (24 qrup = 6 × 4).

## (c) Ədədə çevrilməyən sətirlər

**2 959 sətir** (0.306%) `float()`-a çevrilmədi. Səbəb: generator 0.3% ehtimalla məbləği onluq vergüllə yazır — `id=232` → `"203,67"` (CSV-də dırnaqlı).
Emal: atmadım, `","` → `"."` əvəz edib çevirdim və saydım. Bu sətirlərin cəmi **95 503.01**-dir, yəni ümumi məbləğin **0.2984%**-i.
Əgər onları atsaydım (`TRY_CAST` / `errors="coerce"`), cəm 31 906 079.53 olardı və **24 qrupun hamısı** səhv çıxardı.
Bu sətirlər həm də tipi pozur: DuckDB `amount`-u `VARCHAR`, pandas `object` kimi təxmin edir (ilk 200 sətirdə vergül yoxdur, orada pandas `float64` görür).

## Üç üsul (3-cü və 5-ci addım)

| Üsul | Müddət (s) | tracemalloc pik (MiB) | Proses RSS artımı (MiB) | CƏMİ |
|---|---:|---:|---:|---:|
| Generator (`csv` modulu) | 3.26 | 0.08 | 0.1 | 32 001 582.54 |
| pandas `chunksize=100_000` | 0.61 | 42.69 | 97.3 | 32 001 582.54 |
| DuckDB | **0.12** | 0.01* | 57.4 | 32 001 582.54 |

Üç nəticə 24 qrupun hər birində sentə qədər eynidir (`results/three_ways.md`). *tracemalloc yalnız Python heap-i görür; DuckDB C++-da yaddaş ayırdığı üçün real yaddaşı RSS göstərir.
Generator ən az yaddaş işlədir (pik 76 KiB — bir sətir + 24 açarlı lüğət), amma DuckDB-dən 27 dəfə yavaşdır.
Float ilə toplasaydım Python cəmi `32001582.539999995`, pandas `32001582.54` verir (qrup fərqi maks. 1.9e-08) — buna görə hər üç üsulda sentlərlə (int / DECIMAL) topladım.

## Məsləhətlərdən öyrəndiklərim

- `wc -l` / `du -h` / `head -5`: faylı açmadan 966 153 sətir və 41M olduğunu, `"Bakı, Nərimanov"`-un dırnaqda olduğunu gördüm.
- `cProfile -s cumtime`: 3.59 s-in 2.32 s-i `read_rows`-da (CSV parse + `dict(zip())`) gedir, toplamanın özü yox.
- `ParquetFile(...).metadata`: zstd faylı 1 row group, `amount` min 0.23 / max 2371.71, `sold_at` 2026-01-01…2026-11-28.
- `DESCRIBE`: DuckDB `amount`-u `VARCHAR`, `sold_at`-ı `DATE` təxmin edir; pandas hər ikisini `object`.
