"""
MarketLens — Stage 4a: market trend + simple forward forecast.

Deliberately simple and explainable (not a heavy time-series model):
  - NSW median sale price per year, split house vs unit  (the headline trend)
  - a straight-line projection of the next 2 years fitted on the last 8 years
  - "hottest segments": post codes with the strongest recent growth (min volume)

Writes: data/app/forecast.json
"""
from __future__ import annotations
import json
import time
from pathlib import Path

import numpy as np
from pyspark.sql import SparkSession, functions as F, Window

ENGINE_DIR = Path(__file__).resolve().parents[1]
CLEAN = ENGINE_DIR / "data" / "clean" / "property.parquet"
APP = ENGINE_DIR / "data" / "app"

FIT_YEARS = 8          # fit the projection on the most recent N years
PROJECT = 2            # project this many years forward
LAST_YEAR = 2023       # 2024 is partial in this data — treat 2023 as last full year


def build_spark() -> SparkSession:
    return (SparkSession.builder.appName("marketlens-forecast")
            .master("local[4]")
            .config("spark.sql.session.timeZone", "Australia/Melbourne")
            .config("spark.driver.memory", "4g")
            .config("spark.sql.ansi.enabled", "false")
            .getOrCreate())


def project(years: list[int], medians: list[float]) -> list[dict]:
    """Fit a straight line on the last FIT_YEARS points; project PROJECT years."""
    ys, ms = np.array(years[-FIT_YEARS:]), np.array(medians[-FIT_YEARS:])
    if len(ys) < 3:
        return []
    slope, intercept = np.polyfit(ys, ms, 1)
    out = []
    for k in range(1, PROJECT + 1):
        yr = int(years[-1]) + k
        out.append({"year": yr, "median": round(float(slope * yr + intercept)), "projected": True})
    return out


def main() -> None:
    t0 = time.time()
    spark = build_spark()
    spark.sparkContext.setLogLevel("ERROR")
    df = spark.read.parquet(str(CLEAN)).filter(
        (F.col("contract_year") >= 2005) & (F.col("contract_year") <= LAST_YEAR) &
        (F.col("purchase_price").between(50_000, 20_000_000)))

    # -- headline: NSW median by year x property_type -------------------------
    med = (df.groupBy("contract_year", "property_type")
             .agg(F.expr("percentile_approx(purchase_price, 0.5)").alias("median"),
                  F.count("*").alias("n"))
             .orderBy("contract_year"))
    rows = [r.asDict() for r in med.collect()]
    years = sorted({int(r["contract_year"]) for r in rows})
    trend = {"years": years, "series": {}, "projection": {}}
    for ptype in ("house", "unit"):
        pts = {int(r["contract_year"]): (float(r["median"]), int(r["n"]))
               for r in rows if r["property_type"] == ptype}
        medians = [round(pts[y][0]) if y in pts else None for y in years]
        counts = [pts[y][1] if y in pts else 0 for y in years]
        trend["series"][ptype] = {"median": medians, "n": counts}
        valid_years = [y for y in years if y in pts]
        trend["projection"][ptype] = project(valid_years, [pts[y][0] for y in valid_years])
    print(f"[forecast] trend years {years[0]}-{years[-1]}")

    # -- hottest segments: post codes by recent CAGR (>=3yr, min volume) ------
    recent = df.filter(F.col("contract_year") >= LAST_YEAR - 5)
    pc = (recent.groupBy("post_code", "contract_year")
                .agg(F.expr("percentile_approx(purchase_price,0.5)").alias("median"),
                     F.count("*").alias("n")))
    # keep post codes with decent volume across the window
    vol = pc.groupBy("post_code").agg(F.sum("n").alias("total_n"))
    keep = vol.filter(F.col("total_n") >= 400)
    pc = pc.join(keep, "post_code")
    first = Window.partitionBy("post_code").orderBy("contract_year")
    last = Window.partitionBy("post_code").orderBy(F.desc("contract_year"))
    growth_rows = (pc.withColumn("rn_first", F.row_number().over(first))
                     .withColumn("rn_last", F.row_number().over(last)))
    firsts = {r["post_code"]: (int(r["contract_year"]), float(r["median"]))
              for r in growth_rows.filter("rn_first=1").collect()}
    lasts = {r["post_code"]: (int(r["contract_year"]), float(r["median"]))
             for r in growth_rows.filter("rn_last=1").collect()}
    totals = {r["post_code"]: int(r["total_n"]) for r in keep.collect()}
    hot = []
    for pcode, (y0, m0) in firsts.items():
        if pcode in lasts and pcode in totals:
            y1, m1 = lasts[pcode]
            if y1 > y0 and m0 > 0:
                cagr = (m1 / m0) ** (1 / (y1 - y0)) - 1
                hot.append({"post_code": pcode, "cagr_pct": round(cagr * 100, 1),
                            "median_now": round(m1), "median_then": round(m0),
                            "from_year": y0, "to_year": y1, "n": totals[pcode]})
    hot.sort(key=lambda d: d["cagr_pct"], reverse=True)

    APP.mkdir(parents=True, exist_ok=True)
    (APP / "forecast.json").write_text(json.dumps(
        {"trend": trend, "hottest": hot[:12], "coolest": hot[-8:][::-1],
         "fit_years": FIT_YEARS, "projected_years": PROJECT}, indent=2))
    print(f"[forecast] {len(hot)} post codes ranked. Top mover: "
          f"{hot[0]['post_code']} +{hot[0]['cagr_pct']}%/yr. DONE in {time.time()-t0:.1f}s")
    spark.stop()


if __name__ == "__main__":
    main()
