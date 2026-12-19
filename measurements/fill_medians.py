#!/usr/bin/env python3
"""Fill the median column of measurements/results_raw.csv (standard library only).

For every row where run_1, run_2 and run_3 are all plain numbers, the median is
written and status becomes MEASURED. Rows with missing or non-numeric runs are
left unchanged and listed as still pending.

  python3 measurements/fill_medians.py                 # updates results_raw.csv in place
  python3 measurements/fill_medians.py --dry-run       # only print what would change
"""
import argparse
import csv
import pathlib
import statistics

DEFAULT = pathlib.Path(__file__).with_name("results_raw.csv")


def to_float(value):
    try:
        return float(value.strip())
    except (AttributeError, ValueError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("csv", nargs="?", default=str(DEFAULT))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    path = pathlib.Path(args.csv)
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames
        rows = list(reader)

    pending = []
    for row in rows:
        runs = [to_float(row[k]) for k in ("run_1", "run_2", "run_3")]
        label = f"{row['measure']}/{row['model']}"
        if None in runs:
            pending.append(label)
            continue
        median = statistics.median(runs)
        row["median"] = f"{median:g}"
        row["status"] = "MEASURED"
        print(f"{label:<32} runs={runs} median={row['median']} {row['unit']}")

    if pending:
        print("\nStill pending (missing or non-numeric runs):")
        for label in pending:
            print("  -", label)

    if not args.dry_run:
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
