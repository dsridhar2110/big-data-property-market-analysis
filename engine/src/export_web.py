"""
MarketLens — Stage 5: export precomputed JSON for the web product.

Computes the overview KPIs + the browsable segment table with Spark, folds in the
model / forecast / anomaly artifacts, and writes everything the static Next.js app
reads at build time into web/public/data (+ copies the charts).
"""
from __future__ import annotations
import json
import shutil
import time
from pathlib import Path

from pyspark.sql import SparkSession, functions as F, Window

ENGINE_DIR = Path(__file__).resolve().parents[1]
ROOT = ENGINE_DIR.parent
CLEAN = ENGINE_DIR / "data" / "clean" / "property.parquet"
APP = ENGINE_DIR / "data" / "app"
WEB_DATA = ROOT / "web" / "public" / "data"
WEB_CHARTS = ROOT / "web" / "public" / "charts"

LAST_YEAR, PREV_YEAR = 2023, 2022      # last full year vs prior for YoY
MIN_SEG_N = 50                          # min sales in the last year to list a post code


def build_spark() -> SparkSession:
    return (SparkSession.builder.appName("marketlens-export")
            .master("local[4]")
            .config("spark.sql.session.timeZone", "Australia/Melbourne")
            .config("spark.driver.memory", "4g")
            .config("spark.sql.ansi.enabled", "false")
            .getOrCreate())


def median_by(df, *group):
    return (df.groupBy(*group)
              .agg(F.expr("percentile_approx(purchase_price,0.5)").alias("median"),
                   F.count("*").alias("n")))


def main() -> None:
    t0 = time.time()
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    spark = build_spark()
    spark.sparkContext.setLogLevel("ERROR")

    df = spark.read.parquet(str(CLEAN)).filter(
        F.col("purchase_price").between(50_000, 20_000_000))
    n_total = df.count()

    last = df.filter(F.col("contract_year") == LAST_YEAR)
    prev = df.filter(F.col("contract_year") == PREV_YEAR)

    # -- overview KPIs --------------------------------------------------------
    def med_price(frame, ptype):
        r = frame.filter(F.col("property_type") == ptype).agg(
            F.expr("percentile_approx(purchase_price,0.5)").alias("m")).collect()
        return float(r[0]["m"]) if r and r[0]["m"] is not None else None

    house_now, house_prev = med_price(last, "house"), med_price(prev, "house")
    unit_now, unit_prev = med_price(last, "unit"), med_price(prev, "unit")
    n_pc = df.select("post_code").distinct().count()
    n_council = df.select("council_id").distinct().count()

    metrics = json.loads((APP / "metrics.json").read_text())
    anomalies = json.loads((APP / "anomalies.json").read_text())
    forecast = json.loads((APP / "forecast.json").read_text())

    overview = {
        "n_total": int(n_total),
        "last_year": LAST_YEAR,
        "year_min": int(df.agg(F.min("contract_year")).collect()[0][0]),
        "year_max": int(df.agg(F.max("contract_year")).collect()[0][0]),
        "median_house": round(house_now) if house_now else None,
        "median_unit": round(unit_now) if unit_now else None,
        "yoy_house_pct": round((house_now / house_prev - 1) * 100, 1) if house_now and house_prev else None,
        "yoy_unit_pct": round((unit_now / unit_prev - 1) * 100, 1) if unit_now and unit_prev else None,
        "n_post_codes": int(n_pc),
        "n_councils": int(n_council),
        "model_med_ape": metrics["model"]["med_ape"],
        "model_r2_log": metrics["model"]["r2_log"],
        "n_flagged": anomalies["n_flagged"],
        "n_scored": anomalies["n_scored"],
        "top_mover": forecast["hottest"][0] if forecast["hottest"] else None,
    }
    (WEB_DATA / "overview.json").write_text(json.dumps(overview, indent=2))

    # -- segment table: per post code, last-year median + YoY + volume --------
    med_last = {r["post_code"]: (float(r["median"]), int(r["n"]))
                for r in median_by(last, "post_code").collect()}
    med_prev = {r["post_code"]: float(r["median"])
                for r in median_by(prev, "post_code").collect()}
    # dominant property_type + council per post code (for display)
    dom = (last.groupBy("post_code", "property_type").count()
               .withColumn("rn", F.row_number().over(
                   Window.partitionBy("post_code").orderBy(F.desc("count"))))
               .filter("rn=1"))
    dom_type = {r["post_code"]: r["property_type"] for r in dom.collect()}

    segments = []
    for pc, (m, n) in med_last.items():
        if n < MIN_SEG_N or pc is None:
            continue
        mp = med_prev.get(pc)
        segments.append({
            "post_code": pc, "median": round(m), "n": n,
            "yoy_pct": round((m / mp - 1) * 100, 1) if mp else None,
            "type": dom_type.get(pc, "house"),
        })
    segments.sort(key=lambda s: s["n"], reverse=True)
    (WEB_DATA / "segments.json").write_text(json.dumps({"last_year": LAST_YEAR, "segments": segments}, indent=2))

    # -- fold model metrics into a web-friendly model.json --------------------
    model_json = dict(metrics)
    model_json["charts"] = ["pred_vs_actual.png", "ape_hist.png", "importance.png", "ape_by_band.png"]
    (WEB_DATA / "model.json").write_text(json.dumps(model_json, indent=2))

    # -- copy forecast + anomalies through, and the charts --------------------
    shutil.copy(APP / "forecast.json", WEB_DATA / "forecast.json")
    shutil.copy(APP / "anomalies.json", WEB_DATA / "anomalies.json")
    WEB_CHARTS.mkdir(parents=True, exist_ok=True)
    for png in (APP / "charts").glob("*.png"):
        shutil.copy(png, WEB_CHARTS / png.name)

    print(f"[export] wrote overview + {len(segments)} segments + model/forecast/anomalies + charts")
    print(f"[export] KPIs: median house ${overview['median_house']:,} "
          f"(YoY {overview['yoy_house_pct']}%), {overview['n_flagged']:,} flagged, "
          f"model MedAPE {overview['model_med_ape']}%")
    print(f"[export] DONE in {time.time()-t0:.1f}s")
    spark.stop()


if __name__ == "__main__":
    main()
