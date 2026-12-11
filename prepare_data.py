"""Select the required columns from the original Home Credit CSV files."""
import argparse
import csv
from pathlib import Path

COLUMNS = {
    "application_train": (
        "SK_ID_CURR", "TARGET", "AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY",
    ),
    "previous_application": ("SK_ID_CURR", "SK_ID_PREV", "NAME_CONTRACT_STATUS"),
    "bureau": ("SK_ID_CURR", "SK_ID_BUREAU"),
}


def prepare(source_dir, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    for table, columns in COLUMNS.items():
        source = source_dir / f"{table}.csv"
        destination = output_dir / f"{table}_qc.csv"
        if source.resolve() == destination.resolve():
            raise ValueError(f"Input and output must differ: {source}")
        with source.open(encoding="utf-8-sig", newline="") as source_file:
            reader = csv.reader(source_file)
            header = next(reader)
            indices = [header.index(column) for column in columns]
            with destination.open("w", encoding="utf-8", newline="") as output_file:
                writer = csv.writer(output_file)
                writer.writerow(columns)
                count = 0
                for row in reader:
                    writer.writerow([row[index] for index in indices])
                    count += 1
        print(f"{destination.name}: {count:,} rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    prepare(args.source_dir, args.output_dir)
