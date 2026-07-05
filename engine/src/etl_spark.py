"""
MarketLens — Stage 1: Spark ETL over the full NSW property dataset.

Productionizes the cleaning logic from the original FIT5202 notebook (code.ipynb):
  - load the 607MB / 4.85M-row CSV with an explicit schema
  - drop invalid records (purpose_id / council_id null/empty/0; non-positive price)
  - unify area units into area_sqm  (H x 10000, A x 4000, M x 1)
  - join council / purpose / zoning lookups
  - derive a single purpose_class + contract year/month/season
  - write a clean, joined Parquet table (partitioned by contract_year)

This is the "big data at scale" stage. It runs PySpark over ALL rows on purpose —
that is the JD skill being demonstrated. Prints gate stats at each step so the
data-cleaning story is auditable.

Run:  make etl        (from engine/)   — or directly with JAVA_HOME + venv python set.
"""
from __future__ import annotations
import json
import os
import time
from pathlib import Path

from pyspark.sql import SparkSession, functions as F, types as T

# ---- paths -----------------------------------------------------------------
ENGINE_DIR = Path(__file__).resolve().parents[1]          # .../engine
ROOT = ENGINE_DIR.parent                                   # repo root
DATASET = ROOT / "dataset"
OUT = ENGINE_DIR / "data" / "clean"
CSV = DATASET / "nsw_property_price.csv"


def load_lookup(filename: str, id_field: str, val_field: str) -> list[tuple[int, str | None]]:
    """The lookup JSONs wrap their records under a single header-string key.
    Parse in plain Python (files are tiny) and return [(id, value), ...]."""
    with open(DATASET / filename) as fh:
        blob = json.load(fh)
    records = blob[next(iter(blob))]          # unwrap the single header key
    out = []
    for r in records:
        try:
            rid = int(r[id_field])
        except (TypeError, ValueError):
            continue
        val = r.get(val_field)
        out.append((rid, val if val not in ("", None) else None))
    return out


def build_spark() -> SparkSession:
    return (
        SparkSession.builder.appName("marketlens-etl")
        .master("local[4]")                                   # 4 cores locally (assignment spec)
        .config("spark.sql.session.timeZone", "Australia/Melbourne")
        .config("spark.driver.memory", "4g")
        # tolerate malformed values (shifted columns) during parsing: return NULL,
        # don't abort the whole job on one bad row. We then drop the NULLs explicitly.
        .config("spark.sql.ansi.enabled", "false")
        .config("spark.sql.parquet.compression.codec", "snappy")
        .getOrCreate()
    )


# explicit schema — never inferSchema on 4.85M rows (slow + fragile)
SCHEMA = T.StructType([
    T.StructField("property_id", T.LongType()),
    T.StructField("purchase_price", T.DoubleType()),
    T.StructField("address", T.StringType()),
    T.StructField("post_code", T.StringType()),
    T.StructField("property_type", T.StringType()),
    T.StructField("strata_lot_number", T.StringType()),
    T.StructField("property_name", T.StringType()),
    T.StructField("area", T.DoubleType()),
    T.StructField("area_type", T.StringType()),
    T.StructField("iso_contract_date", T.StringType()),
    T.StructField("iso_settlement_date", T.StringType()),
    T.StructField("nature_of_property", T.StringType()),
    T.StructField("legal_description", T.StringType()),
    T.StructField("id", T.LongType()),
    T.StructField("council_id", T.IntegerType()),
    T.StructField("purpose_id", T.IntegerType()),
    T.StructField("zone_id", T.IntegerType()),
])


def main() -> None:
    t0 = time.time()
    spark = build_spark()
    spark.sparkContext.setLogLevel("ERROR")
    print(f"[etl] Spark {spark.version} up in {time.time()-t0:.1f}s")

    # -- load lookups as small broadcastable DataFrames -----------------------
    council = spark.createDataFrame(load_lookup("council.json", "council_id", "council_name"),
                                    ["council_id", "council_code"])
    purpose = spark.createDataFrame(load_lookup("property_purpose.json", "purpose_id", "primary_purpose"),
                                    ["purpose_id", "primary_purpose"])
    zoning = spark.createDataFrame(load_lookup("zoning.json", "zoning_id", "zoning"),
                                   ["zone_id", "zoning"])
    print(f"[etl] lookups: council={council.count()} purpose={purpose.count()} zoning={zoning.count()}")

    # -- load main table ------------------------------------------------------
    raw = spark.read.option("header", True).schema(SCHEMA).csv(str(CSV))
    n_raw = raw.count()
    print(f"[etl] raw rows: {n_raw:,}")

    # -- gate 1: drop invalid ids (assignment rule) ---------------------------
    valid = raw.filter(
        F.col("purpose_id").isNotNull() & (F.col("purpose_id") != 0) &
        F.col("council_id").isNotNull() & (F.col("council_id") != 0)
    )
    n_valid = valid.count()
    print(f"[etl] after id-validity gate: {n_valid:,}  (dropped {n_raw - n_valid:,})")

    # -- gate 2: usable price for modeling ------------------------------------
    priced = valid.filter(F.col("purchase_price").isNotNull() & (F.col("purchase_price") > 0))
    n_priced = priced.count()
    print(f"[etl] after price>0 gate: {n_priced:,}  (dropped {n_valid - n_priced:,})")

    # -- transform: area_sqm (unify units), her rule H/A/M --------------------
    df = priced.withColumn(
        "area_sqm",
        F.round(
            F.when(F.col("area_type") == "H", F.col("area") * 10000)
             .when(F.col("area_type") == "A", F.col("area") * 4000)
             .when(F.col("area_type") == "M", F.col("area") * 1)
             .otherwise(None), 2)
    )

    # -- data-quality gate: some rows have shifted columns (unescaped commas in
    #    address/legal_description), so area_type/date fields hold garbage.
    #    Keep only well-formed rows: area_type in the known set, date parseable.
    #    try_to_date tolerates bad input (returns NULL) instead of throwing (ANSI).
    df = df.withColumn("contract_date", F.to_date("iso_contract_date", "yyyy-MM-dd")) \
           .withColumn("settlement_date", F.to_date("iso_settlement_date", "yyyy-MM-dd"))
    n_before_dq = df.count()
    # Shifted/corrupt rows betray themselves as an unparseable date or a property_type
    # that isn't a real type (it holds a postcode instead). The only real types are
    # house/unit. NOTE: area_type is legitimately NULL for units (no land area) -> keep
    # them; area_sqm just stays NULL and the model leans on property_type instead.
    df = df.filter(
        F.col("contract_date").isNotNull() &
        F.lower(F.col("property_type")).isin("house", "unit")
    )
    n_after_dq = df.count()
    print(f"[etl] after data-quality gate (real property_type + parseable date): "
          f"{n_after_dq:,}  (dropped {n_before_dq - n_after_dq:,} malformed/corrupt rows)")

    # -- transform: dates -> year / month / season ----------------------------
    df = df.withColumn("contract_year", F.year("contract_date")) \
           .withColumn("contract_month", F.month("contract_date")) \
           .withColumn(
               "season",
               F.when(F.col("contract_month").isin(9, 10, 11), "Spring")
                .when(F.col("contract_month").isin(12, 1, 2), "Summer")
                .when(F.col("contract_month").isin(3, 4, 5), "Autumn")
                .when(F.col("contract_month").isin(6, 7, 8), "Winter"))

    # -- join lookups ---------------------------------------------------------
    df = (df.join(F.broadcast(council), "council_id", "left")
            .join(F.broadcast(purpose), "purpose_id", "left")
            .join(F.broadcast(zoning), "zone_id", "left"))

    # -- derive a single purpose_class (priority keyword rules) ---------------
    pp = F.upper(F.coalesce(F.col("primary_purpose"), F.lit("")))
    df = df.withColumn(
        "purpose_class",
        F.when(pp.rlike("HOME|HOUSE|UNIT|FLAT"), "Residence")
         .when(pp.rlike("COMM|RETAIL|SHOP|OFFICE"), "Commercial")
         .when(pp.rlike("WAREHOUSE|FACTORY|INDUST"), "Industrial")
         .when(pp.rlike("FARM"), "Farm")
         .when(pp.rlike("VACANT|LAND"), "Vacant Land")
         .otherwise("Others")
    )

    # -- keep a tidy, model-ready column set ----------------------------------
    clean = df.select(
        "property_id", "purchase_price",
        "post_code", "council_id", "council_code",
        "property_type", "purpose_class", "primary_purpose",
        "zone_id", "zoning",
        "area", "area_type", "area_sqm",
        "contract_date", "settlement_date",
        "contract_year", "contract_month", "season",
        "address",
    ).filter(F.col("contract_year").isNotNull() &
             (F.col("contract_year") >= 1990) & (F.col("contract_year") <= 2025))

    n_clean = clean.count()
    print(f"[etl] final clean rows: {n_clean:,}")

    # -- write partitioned parquet -------------------------------------------
    OUT.mkdir(parents=True, exist_ok=True)
    (clean.repartition("contract_year")
          .write.mode("overwrite")
          .partitionBy("contract_year")
          .parquet(str(OUT / "property.parquet")))
    print(f"[etl] wrote {OUT/'property.parquet'}")

    # -- quick auditable summaries (the 'I cleaned data' story) --------------
    print("\n[etl] purpose_class distribution:")
    clean.groupBy("purpose_class").count().orderBy(F.desc("count")).show(truncate=False)
    print("[etl] rows per contract_year (recent):")
    clean.groupBy("contract_year").count().orderBy(F.desc("contract_year")).show(6, truncate=False)

    spark.stop()
    print(f"[etl] DONE in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
