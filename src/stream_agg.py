import csv
import time
import tracemalloc
from collections import defaultdict

from common import csv_path, format_totals, parse_amount, to_cents


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            yield dict(zip(header, row))


def aggregate(rows):
    totals = defaultdict(int)
    comma_decimal_rows = 0
    comma_decimal_cents = 0
    comma_decimal_examples = []
    for row in rows:
        raw = row["amount"]
        try:
            amount = float(raw)
        except ValueError:
            comma_decimal_rows += 1
            if len(comma_decimal_examples) < 5:
                comma_decimal_examples.append((row["id"], raw))
            amount = parse_amount(raw)
            comma_decimal_cents += to_cents(amount)
        totals[(row["category"], row["store"])] += to_cents(amount)
    return totals, comma_decimal_rows, comma_decimal_cents, comma_decimal_examples


def main():
    path = csv_path()
    tracemalloc.start()
    started = time.perf_counter()
    totals, bad_count, bad_cents, examples = aggregate(read_rows(path))
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(format_totals(totals))
    print()
    print(f"Ədədə birbaşa çevrilməyən sətir: {bad_count}")
    print(f"Bu sətirlərin məbləği: {bad_cents / 100:.2f} ({bad_cents / sum(totals.values()):.4%} cəmdən)")
    print(f"Nümunələr (id, amount): {examples}")
    print(f"Müddət: {elapsed:.2f} s")
    print(f"tracemalloc pik yaddaş: {peak / 1024:.1f} KiB")


if __name__ == "__main__":
    main()
