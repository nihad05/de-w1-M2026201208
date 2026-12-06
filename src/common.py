import sys
from pathlib import Path

STUDENT_ID = 2026201208
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"


def csv_path():
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    return DATA_DIR / f"sales_{STUDENT_ID}.csv"


def parse_amount(raw):
    return float(raw.replace(",", "."))


def to_cents(value):
    return round(value * 100)


def format_totals(totals_in_cents):
    lines = [f"{'category':<12} {'store':<16} {'total':>14}"]
    for (category, store), cents in sorted(totals_in_cents.items()):
        lines.append(f"{category:<12} {store:<16} {cents / 100:>14.2f}")
    grand = sum(totals_in_cents.values())
    lines.append(f"{'CƏMİ':<29} {grand / 100:>14.2f}")
    return "\n".join(lines)
