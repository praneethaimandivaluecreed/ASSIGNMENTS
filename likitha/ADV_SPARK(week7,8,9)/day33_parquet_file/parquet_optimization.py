"""
The script creates:
  1. poor_layout/   - one unpartitioned Parquet output file
  2. optimized/     - partitioned by trade_month, using Snappy compression
"""
import os
import sys
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, date_format, to_date

def parquet_files(path):
    return [
        os.path.join(root, name)
        for root, _, files in os.walk(path)
        for name in files
        if name.endswith(".parquet")
    ]

def total_bytes(paths):
    return sum(os.path.getsize(path) for path in paths)

def main():
    input_csv = sys.argv[1] if len(sys.argv) > 1 else "trades.csv"
    output_root = sys.argv[2] if len(sys.argv) > 2 else "output"

    spark = (SparkSession.builder
             .appName("Day33-Parquet-Optimization")
             .getOrCreate())

    trades = (spark.read
              .option("header", True)
              .option("inferSchema", True)
              .csv(input_csv)
              .withColumn("trade_date", to_date(col("trade_date"))))

    # Create a month key for a practical, low-cardinality partition column.
    prepared = trades.withColumn(
        "trade_month", date_format(col("trade_date"), "yyyy-MM")
    )

    poor_path = os.path.join(output_root, "poor_layout")
    optimized_path = os.path.join(output_root, "optimized")

    # Baseline: deliberately force all rows into one output partition.
    (prepared.drop("trade_month")
     .coalesce(1)
     .write.mode("overwrite")
     .option("compression", "snappy")
     .parquet(poor_path))

    # Redesign: distribute by month, then write one file per month folder.
    # For this small sample, one file per month avoids tiny-file proliferation.
    (prepared.repartition(12, "trade_month")
     .write.mode("overwrite")
     .partitionBy("trade_month")
     .option("compression", "snappy")
     .parquet(optimized_path))

    poor_files = parquet_files(poor_path)
    optimized_files = parquet_files(optimized_path)

    print("\n========== DATASET COMPARISON ==========")
    print(f"Input rows: {trades.count()}")
    print(f"Poor layout: {len(poor_files)} Parquet file(s), "
          f"{total_bytes(poor_files):,} bytes")
    print(f"Optimized:   {len(optimized_files)} Parquet file(s), "
          f"{total_bytes(optimized_files):,} bytes")

    print("\nOptimized partition folders:")
    for name in sorted(os.listdir(optimized_path)):
        full_path = os.path.join(optimized_path, name)
        if os.path.isdir(full_path) and name.startswith("trade_month="):
            count = len(parquet_files(full_path))
            print(f"  {name}: {count} file(s)")

    # Demonstrate partition pruning with a month filter.
    print("\nSample filtered query (January 2025):")
    result = (spark.read.parquet(optimized_path)
              .filter(col("trade_month") == "2025-01"))
    result.select("trade_id", "trade_date", "commodity", "quantity").show(5, False)

    spark.stop()

if __name__ == "__main__":
    main()
