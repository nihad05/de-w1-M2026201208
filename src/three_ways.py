import json
import resource
import subprocess
import sys
import time
import tracemalloc
from collections import defaultdict

import duckdb
import pandas as pd

from common import RESULTS_DIR, csv_path, format_totals
from stream_agg import aggregate, read_rows

CHUNK_SIZE = 100_000


def generator_totals(path):
    totals, _, _, _ = aggregate(read_rows(path))
    return totals


def pandas_chunk_totals(path):
    totals = defaultdict(int)
    chunks = pd.read_csv(path, chunksize=CHUNK_SIZE, dtype={"amount": str})
    for chunk in chunks:
        cents = (chunk["amount"].str.replace(",", ".", regex=False).astype(float) * 100).round().astype("int64")
        grouped = cents.groupby([chunk["category"], chunk["store"]]).sum()
        for key, value in grouped.items():
            totals[key] += int(value)
    return totals


def duckdb_totals(path):
    rows = duckdb.sql(
        f"""
        SELECT category, store,
               CAST(SUM(CAST(REPLACE(amount, ',', '.') AS DECIMAL(18, 2))) * 100 AS BIGINT) AS cents
        FROM read_csv('{path}', header = true, types = {{'amount': 'VARCHAR'}})
        GROUP BY category, store
        """
    ).fetchall()
    return {(category, store): cents for category, store, cents in rows}


def duckdb_naive_totals(path):
    rows = duckdb.sql(
        f"""
        SELECT category, store, CAST(ROUND(SUM(TRY_CAST(amount AS DOUBLE)) * 100) AS BIGINT) AS cents
        FROM '{path}'
        GROUP BY category, store
        """
    ).fetchall()
    return {(category, store): cents for category, store, cents in rows}


METHODS = {
    "generator": generator_totals,
    "pandas_chunksize": pandas_chunk_totals,
    "duckdb": duckdb_totals,
    "duckdb_naive_try_cast": duckdb_naive_totals,
}


def peak_rss_mib():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
    return peak / divisor


def run_single(method, path):
    baseline_rss = peak_rss_mib()
    tracemalloc.start()
    started = time.perf_counter()
    totals = METHODS[method](path)
    elapsed = time.perf_counter() - started
    _, traced_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(json.dumps({
        "seconds": elapsed,
        "tracemalloc_peak_mib": traced_peak / 1024 / 1024,
        "baseline_rss_mib": baseline_rss,
        "peak_rss_mib": peak_rss_mib(),
        "totals": [[category, store, cents] for (category, store), cents in totals.items()],
    }))


def measure_in_subprocess(method, path):
    output = subprocess.run(
        [sys.executable, __file__, "--single", method, str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    result = json.loads(output)
    result["totals"] = {(category, store): cents for category, store, cents in result["totals"]}
    return result


def compare(results):
    reference = results["generator"]["totals"]
    lines = []
    for method, result in results.items():
        totals = result["totals"]
        differing = [key for key in reference if totals.get(key) != reference[key]]
        diff_cents = sum(totals.values()) - sum(reference.values())
        verdict = "eyni" if not differing and totals.keys() == reference.keys() else f"{len(differing)} qrup fərqli"
        lines.append(f"{method}: {verdict}, cəm fərqi {diff_cents / 100:.2f}")
    return "\n".join(lines)


def main():
    path = csv_path()
    results = {method: measure_in_subprocess(method, path) for method in METHODS}
    table = [
        "| Üsul | Müddət (s) | tracemalloc pik (MiB) | Proses RSS pik (MiB) | RSS artımı (MiB) | CƏMİ |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for method, r in results.items():
        table.append(
            f"| {method} | {r['seconds']:.2f} | {r['tracemalloc_peak_mib']:.2f} | {r['peak_rss_mib']:.1f} "
            f"| {r['peak_rss_mib'] - r['baseline_rss_mib']:.1f} | {sum(r['totals'].values()) / 100:.2f} |"
        )
    report = "\n".join([
        "\n".join(table),
        "",
        "Generator nəticəsi ilə müqayisə (sent dəqiqliyi ilə):",
        compare(results),
        "",
        "```",
        format_totals(results["duckdb"]["totals"]),
        "```",
    ])
    print(report)
    (RESULTS_DIR / "three_ways.md").write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--single":
        run_single(sys.argv[2], sys.argv[3])
    else:
        main()
