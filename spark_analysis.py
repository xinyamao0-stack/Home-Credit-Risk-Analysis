"""Reproduce the PostgreSQL credit-risk checks with local PySpark."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path

from pyspark.sql import SparkSession, functions as F

BASELINE = {
    "applications": 307511,
    "unique_ids": 307511,
    "positive_labels": 24825,
    "matched_previous": 291057,
    "matched_bureau": 263491,
}


def read_csv(spark, directory, filename, schema):
    return spark.read.options(
        header=True, enforceSchema=False, mode="FAILFAST"
    ).schema(schema).csv((directory / filename).resolve().as_posix())


def compare_groups(rows, reference_file):
    with reference_file.open(encoding="utf-8-sig", newline="") as source:
        expected = {
            (int(row["band_order"]), row["history_group"]): (
                int(row["application_count"]),
                int(row["payment_difficulty_count"]),
                Decimal(row["payment_difficulty_rate"]),
            )
            for row in csv.DictReader(source)
        }
    actual = {(row.band_order, row.history_group): row for row in rows}
    if actual.keys() != expected.keys():
        raise ValueError("PySpark and PostgreSQL group keys differ.")
    for key, (count, positives, rate) in expected.items():
        row = actual[key]
        actual_rate = Decimal(row.payment_difficulty_count) / row.application_count
        if (row.application_count, row.payment_difficulty_count) != (count, positives):
            raise ValueError(f"Count mismatch for {key}: {row}")
        if abs(actual_rate - rate) > Decimal("0.000000000001"):
            raise ValueError(f"Rate mismatch for {key}: {actual_rate} vs {rate}")


def run(spark, directory, reference_file):
    applications = read_csv(
        spark, directory, "application_train_qc.csv",
        "SK_ID_CURR INT, TARGET INT, AMT_INCOME_TOTAL DECIMAL(24,8), "
        "AMT_CREDIT DECIMAL(24,8), AMT_ANNUITY DECIMAL(24,8)",
    )
    previous = read_csv(
        spark, directory, "previous_application_qc.csv",
        "SK_ID_CURR INT, SK_ID_PREV INT, NAME_CONTRACT_STATUS STRING",
    )
    bureau = read_csv(
        spark, directory, "bureau_qc.csv", "SK_ID_CURR INT, SK_ID_BUREAU INT",
    )
    previous_summary = previous.groupBy("SK_ID_CURR").agg(
        F.count("*").alias("previous_application_count"),
        F.count(F.when(F.col("NAME_CONTRACT_STATUS") == "Refused", 1))
        .alias("previous_refused_count"),
    )
    bureau_summary = bureau.groupBy("SK_ID_CURR").agg(
        F.count("*").alias("bureau_record_count"),
    )
    joined = (
        applications.join(previous_summary, "SK_ID_CURR", "left")
        .join(bureau_summary, "SK_ID_CURR", "left")
        .cache()
    )
    totals = joined.agg(
        F.count("*").alias("applications"),
        F.countDistinct("SK_ID_CURR").alias("unique_ids"),
        F.sum("TARGET").alias("positive_labels"),
        F.count("previous_application_count").alias("matched_previous"),
        F.count("bureau_record_count").alias("matched_bureau"),
    ).first().asDict()
    if totals != BASELINE:
        raise ValueError(f"Application reconciliation failed: {totals}")
    print(f"Application reconciliation passed: {totals}")

    income = F.col("AMT_INCOME_TOTAL")
    annuity = F.col("AMT_ANNUITY")
    refused = F.col("previous_refused_count")
    band = (
        F.when(annuity * 10 < income, 1)
        .when(annuity * 5 < income, 2)
        .when(annuity * 10 < income * 3, 3)
        .otherwise(4)
    )
    groups = (
        joined.where((income > 0) & (annuity > 0) & refused.isNotNull())
        .withColumn("band_order", band)
        .withColumn(
            "history_group",
            F.when(refused > 0, "有历史拒绝记录").otherwise("有历史申请、无拒绝记录"),
        )
        .groupBy("band_order", "history_group")
        .agg(
            F.count("*").alias("application_count"),
            F.sum("TARGET").alias("payment_difficulty_count"),
            F.avg("TARGET").alias("payment_difficulty_rate"),
        )
        .orderBy("band_order", "history_group")
    )
    rows = groups.collect()
    compare_groups(rows, reference_file)
    for row in rows:
        print(row)
    print(f"All {len(rows)} Tableau input groups match the PostgreSQL export.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qc_dir", type=Path, help="Directory containing the three QC CSV files")
    parser.add_argument(
        "--reference", type=Path,
        default=Path(__file__).resolve().with_name("risk_by_annuity_and_history.csv"),
        help="Reference PostgreSQL export",
    )
    args = parser.parse_args()
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("Home Credit PostgreSQL Reconciliation")
        .config("spark.sql.shuffle.partitions", 8)
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    try:
        run(spark, args.qc_dir, args.reference)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
