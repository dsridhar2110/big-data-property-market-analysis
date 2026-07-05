"""
MarketLens — Stage 2: build the model-ready feature table.

Reads the clean Parquet, trims implausible prices, adds log_price, and writes:
  - data/features.parquet          full table (used later to score EVERY txn for anomalies)
  - data/features_sample.parquet   a coalesced sample for fast model iteration in pandas

Kept deliberately simple and explainable — the feature set is the story we defend:
location (post_code / council), property_type (house vs unit), zoning, size, and time.
"""
from __future__ import annotations
import time
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

ENGINE_DIR = Path(__file__).resolve().parents[1]
CLEAN = ENGINE_DIR / "data" / "clean" / "property.parquet"
OUT = ENGINE_DIR / "data"

# plausible residential price band — trims data-entry noise and the ultra-rare tail
# that would otherwise dominate the loss. Reported, not hidden.
PRICE_MIN, PRICE_MAX = 50_000, 20_000_000
SAMPLE_FRACTION = 0.12          # ~500K rows — representative, laptop-fast to train


def build_spark() -> SparkSession:
    return (SparkSession.builder.appName("marketlens-features")
            .master("local[4]")
            .config("spark.sql.session.timeZone", "Australia/Melbourne")
            .config("spark.driver.memory", "4g")
            .config("spark.sql.ansi.enabled", "false")
            .getOrCreate())


def main() -> None:
    t0 = time.time()
    spark = build_spark()
    spark.sparkContext.setLogLevel("ERROR")

    df = spark.read.parquet(str(CLEAN))
    n0 = df.count()

    df = df.filter((F.col("purchase_price") >= PRICE_MIN) &
                   (F.col("purchase_price") <= PRICE_MAX))
    n1 = df.count()
    print(f"[features] price band [{PRICE_MIN:,},{PRICE_MAX:,}]: kept {n1:,} / {n0:,} "
          f"(trimmed {n0 - n1:,})")

    feats = df.select(
        "property_id",
        "purchase_price",
        F.log("purchase_price").alias("log_price"),
        "property_type",
        "post_code",
        "council_id",
        "zoning",
        "purpose_class",
        "area_sqm",
        "contract_date",
        "contract_year",
        "contract_month",
        "season",
        "address",
    )

    # full table (partitioned) — needed to score every transaction for anomalies
    (feats.write.mode("overwrite").parquet(str(OUT / "features.parquet")))
    print(f"[features] wrote full features.parquet ({n1:,} rows)")

    # sample for model training — one file so pandas can read it directly
    sample = feats.sample(withReplacement=False, fraction=SAMPLE_FRACTION, seed=42)
    (sample.coalesce(1).write.mode("overwrite").parquet(str(OUT / "features_sample.parquet")))
    ns = sample.count()
    print(f"[features] wrote features_sample.parquet ({ns:,} rows)")

    spark.stop()
    print(f"[features] DONE in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
