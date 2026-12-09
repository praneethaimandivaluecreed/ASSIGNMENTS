"""
File-source Structured Streaming assignment.
Run with: python streaming_job.py
Input: JSON files placed in ./input (one or more new files per batch).
"""

from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, window, count, sum as spark_sum, avg, to_timestamp
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType,
    IntegerType, DoubleType
)

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output" / "windowed_metrics"
CHECKPOINT_DIR = ROOT / "checkpoints" / "windowed_metrics"

for folder in (INPUT_DIR, OUTPUT_DIR, CHECKPOINT_DIR):
    folder.mkdir(parents=True, exist_ok=True)

spark = (
    SparkSession.builder
    .appName("FestivalFileSourceStreaming")
    .master("local[*]")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

event_schema = StructType([
    StructField("event_id", StringType(), False),
    StructField("event_type", StringType(), False),
    StructField("event_time", TimestampType(), False),
    StructField("venue", StringType(), True),
    StructField("quantity", IntegerType(), True),
    StructField("amount", DoubleType(), True)
])

# File-source streams should use an explicit schema.
events = (
    spark.readStream
    .format("json")
    .schema(event_schema)
    .option("maxFilesPerTrigger", 1)
    .load(str(INPUT_DIR))
)

valid_events = (
    events
    .filter(col("event_id").isNotNull())
    .filter(col("event_type").isNotNull())
    .filter(col("event_time").isNotNull())
    .filter(col("quantity").isNull() | (col("quantity") >= 0))
    .withColumn("venue", col("venue"))
)

# Watermark controls how long Spark retains state for late event-time data.
# A 10-minute tumbling window groups events into non-overlapping intervals.
windowed_metrics = (
    valid_events
    .withWatermark("event_time", "10 minutes")
    .groupBy(
        window(col("event_time"), "10 minutes"),
        col("event_type"),
        col("venue")
    )
    .agg(
        count("*").alias("event_count"),
        spark_sum("quantity").alias("total_quantity"),
        spark_sum("amount").alias("total_amount"),
        avg("amount").alias("average_amount")
    )
)

query = (
    windowed_metrics.writeStream
    .format("console")
    .outputMode("append")
    .option("truncate", False)
    .option("checkpointLocation", str(CHECKPOINT_DIR))
    .trigger(processingTime="30 seconds")
    .start()
)

print("Streaming query started. Add NEW JSON files to:", INPUT_DIR)
print("Stop with Ctrl+C.")
try:
    query.awaitTermination()
except KeyboardInterrupt:
    query.stop()
    print("Streaming query stopped.")
finally:
    spark.stop()
