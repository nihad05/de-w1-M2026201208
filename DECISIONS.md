# Qərar jurnalı (ID M2026201208)

## 1. Vergüllü məbləğləri atmaq yox, düzəltmək

- **Seçdim:** `"203,67"` kimi dəyərlərdə `,` → `.` əvəz edib saymaq və cəmə daxil etmək.
- **Rədd etdim:** sətirləri atmaq (`errors="coerce"`, DuckDB `TRY_CAST`).
- **Niyə:** mənim datamda belə sətir 2 959-dur və onların məbləği 95 503.01-dir. Atsaydım cəm 32 001 582.54 əvəzinə 31 906 079.53 olardı və 24 qrupun hamısı səhv çıxardı. Dəyərlər pozulmuş deyil, sadəcə başqa onluq ayırıcı ilə yazılıb — hamısı `rəqəm,rəqəm` formasındadır, ona görə düzəltmək təhlükəsizdir.

## 2. Məbləği float yox, sentlərlə (tam ədəd / DECIMAL) toplamaq

- **Seçdim:** generator və pandas-da `round(amount * 100)` ilə int, DuckDB-də `DECIMAL(18, 2)`.
- **Rədd etdim:** sadə `float` cəmi.
- **Niyə:** float ilə Python cəmi `32001582.539999995`, pandas isə `32001582.54` verdi; qruplarda fərq 1.9e-08-ə qədər idi. Tapşırıq "üç nəticə eyni olmalıdır" deyir — sentlərlə toplayanda 24 qrupun hər biri bit-bit eyni çıxır və müqayisə tolerans tələb etmir.

## 3. Formatlarda `amount`-u təmizlənmiş `float64`, `sold_at`-ı `date32` saxlamaq

- **Seçdim:** CSV-ni pyarrow ilə `amount` = string oxuyub vergülü düzəltdikdən sonra `float64`-ə çevirmək, sonra JSONL/Parquet yazmaq.
- **Rədd etdim:** CSV-ni olduğu kimi çevirmək (avtomatik təxmin).
- **Niyə:** 2 959 vergüllü dəyər ucbatından avtomatik təxmin `amount`-u string edir (DuckDB `DESCRIBE` → `VARCHAR`). String sütun Parquet-də həm böyük olur, həm də hər oxuyanı eyni təmizləməni təkrarlamağa məcbur edir. Təmiz `float64` ilə zstd faylı 4.59 MB oldu, `amount` statistikası (min 0.23, max 2371.71) metadata-da işlək oldu.

## 4. pandas-da `dtype={"amount": str}` vermək

- **Seçdim:** `amount` sütununu hər chunk-da açıq şəkildə string oxumaq.
- **Rədd etdim:** pandas-ın hər chunk üçün tipi özü təxmin etməsi.
- **Niyə:** ilk 200 sətirdə vergül yoxdur (ilk vergüllü `id=232`) və pandas orada `float64` görür; 100 000-lik chunk-ların hamısında isə `object`. Tip chunk-dan asılı olaraq dəyişə bilər — açıq tip nəticəni chunk ölçüsündən asılı etmir.

## 5. Benchmark-da 1 isinmə + 3 ölçmə

- **Seçdim:** hər əməliyyatı bir dəfə ölçmədən işə salıb sonra 3 ölçmənin ortasını götürmək.
- **Rədd etdim:** isinməsiz 3 ölçmə.
- **Niyə:** isinməsiz ilk qaçışda Parquet (snappy) tam oxunma 0.696 s çıxdı, isinmədən sonra 0.016 s — fərq kitabxananın ilk yüklənməsi idi, formatın özü yox. JSONL yazma da 5.43 s-dən 1.61 s-ə düşdü.
