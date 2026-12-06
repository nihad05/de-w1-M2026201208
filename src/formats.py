import statistics
import time

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pv
import pyarrow.json as pj
import pyarrow.parquet as pq

from common import DATA_DIR, RESULTS_DIR, STUDENT_ID, csv_path

RUNS = 3


def load_clean_table(path):
    table = pv.read_csv(
        path,
        convert_options=pv.ConvertOptions(
            column_types={"amount": pa.string(), "sold_at": pa.date32()}
        ),
    )
    amount = pc.cast(pc.replace_substring(table["amount"], ",", "."), pa.float64())
    return table.set_column(table.schema.get_field_index("amount"), "amount", amount)


def write_jsonl(table, path):
    table.to_pandas().to_json(path, orient="records", lines=True, force_ascii=False, date_format="iso")


def average_seconds(action):
    action()
    durations = []
    for _ in range(RUNS):
        started = time.perf_counter()
        action()
        durations.append(time.perf_counter() - started)
    return statistics.mean(durations)


def benchmark(table, source_csv):
    base = DATA_DIR / f"sales_{STUDENT_ID}"
    targets = {
        "JSON Lines": base.with_suffix(".jsonl"),
        "Parquet (snappy)": base.with_name(base.name + "_snappy.parquet"),
        "Parquet (zstd)": base.with_name(base.name + "_zstd.parquet"),
    }
    writers = {
        "JSON Lines": lambda: write_jsonl(table, targets["JSON Lines"]),
        "Parquet (snappy)": lambda: pq.write_table(table, targets["Parquet (snappy)"], compression="snappy"),
        "Parquet (zstd)": lambda: pq.write_table(table, targets["Parquet (zstd)"], compression="zstd"),
    }
    full_readers = {
        "CSV": lambda: pv.read_csv(source_csv),
        "JSON Lines": lambda: pj.read_json(targets["JSON Lines"]),
        "Parquet (snappy)": lambda: pq.read_table(targets["Parquet (snappy)"]),
        "Parquet (zstd)": lambda: pq.read_table(targets["Parquet (zstd)"]),
    }
    amount_readers = {
        "CSV": lambda: pv.read_csv(source_csv, convert_options=pv.ConvertOptions(include_columns=["amount"])),
        "JSON Lines": lambda: pj.read_json(targets["JSON Lines"]).select(["amount"]),
        "Parquet (snappy)": lambda: pq.read_table(targets["Parquet (snappy)"], columns=["amount"]),
        "Parquet (zstd)": lambda: pq.read_table(targets["Parquet (zstd)"], columns=["amount"]),
    }

    rows = [("CSV", source_csv.stat().st_size, None)]
    for name, write in writers.items():
        write_seconds = average_seconds(write)
        rows.append((name, targets[name].stat().st_size, write_seconds))

    report = [
        "| Format | Ölçü (MB) | Yazma (s) | Tam oxunma (s) | Yalnız amount (s) |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, size, write_seconds in rows:
        full = average_seconds(full_readers[name])
        amount_only = average_seconds(amount_readers[name])
        write_cell = "—" if write_seconds is None else f"{write_seconds:.3f}"
        report.append(f"| {name} | {size / 1024 / 1024:.2f} | {write_cell} | {full:.3f} | {amount_only:.3f} |")
    return "\n".join(report)


def main():
    source_csv = csv_path()
    table = load_clean_table(source_csv)
    report = benchmark(table, source_csv)
    print(f"Sətir sayı: {table.num_rows}, ölçmə sayı: {RUNS} (orta)")
    print(report)
    (RESULTS_DIR / "formats.md").write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
