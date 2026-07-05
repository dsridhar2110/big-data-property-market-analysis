# MarketLens — NSW Property Market Intelligence

> An end-to-end data product built on **4.85 million** NSW property sales: big-data ETL in
> **PySpark** → a **fair-price prediction** model → **trend forecasting** → **mispricing
> detection**, all served through a clickable **Next.js** dashboard.
>
> Grown from a Monash FIT5202 big-data assignment into a deployable, interview-ready product.

![Command Center](results/screenshot-command-center.png)

---

## 1. Problem

Property is Australia's largest asset class, yet pricing still runs on anecdote and one-off
agent appraisals. Buyers overpay or miss undervalued stock; lenders and valuers need a fast,
defensible "is this sale price reasonable?" check across millions of records; analysts want
segment-level trend and anomaly signal, not a spreadsheet per suburb. The raw material exists —
millions of government sales records — but in a 607 MB file no one can eyeball.

## 2. Approach

A three-stage pipeline, with every choice made to be **defensible**, not fancy:

- **Big-data ETL (PySpark).** Load the 607 MB / 4.85M-row transaction file with an explicit
  schema, cleanse it (invalid ids, non-positive prices, **shifted/corrupt rows**), unify area
  units, join council/purpose/zoning lookups, and write a partitioned **Parquet** feature table.
  Key data-quality call: units legitimately have *no land area*, so quality was keyed on
  `property_type` + date parseability — keeping **99.7%** of rows instead of wrongly dropping 31%.
- **Fair-price model (scikit-learn).** Gradient-boosted trees on **log-price**, with a strict
  **time-based split** (train ≤2021, test 2022+) so it never trains on the future. Location is
  target-encoded (smoothed historical median, fit on train only). Benchmarked against an honest
  **location-median baseline**.
- **Forecast + anomaly, from the same foundation.** A transparent straight-line projection of
  median price by segment; and a **mispricing flag** = large residual between predicted and
  actual price (one model, two products), framed as a human-in-the-loop worklist.
- **Product layer (Next.js 16 + Recharts).** The engine precomputes JSON; the site is fully
  static — reliable to demo, trivial to deploy.

## 3. Result

Tested on **40,099 unseen 2022–2024 sales**:

| Metric | MarketLens | Location-median baseline |
|---|---|---|
| Median absolute % error | **22.4%** | 52.9% |
| Median absolute error | **$178,700** | $430,000 |
| R² (log price) | **0.587** | −0.532 |

- **R² 0.587** sits in the believable zone for coarse features (location, type, size, zoning,
  date) — not a suspiciously perfect number. Error is tightest in the liquid $500K–$1M core (17%).
- **Location and land size dominate** the prediction — confirming the exploratory finding.
- **Mispricing detection** flagged 11.5% of recent sales; the top flags are premium suburbs
  (Darling Point, Rose Bay, Randwick) "sold" ~90% below fair value — non-arms-length transfers
  and data errors a valuer would want pulled.

<p align="center">
  <img src="results/model-pred-vs-actual.png" width="46%" alt="Predicted vs actual"/>
  <img src="results/screenshot-mispricing.png" width="46%" alt="Mispricing worklist"/>
</p>

## 4. What it demonstrates

The full shape of a production predictive-analytics pipeline over high-volume machine/event
data: **big-data ETL at scale → a validated predictive model → an anomaly worklist → a
stakeholder-facing product** — with honest evaluation (time-based split, a beaten baseline,
error-by-segment, disclosed limitations) and a reproducible one-command pipeline. The tech
maps 1:1 onto an Azure/Databricks/Snowflake stack: swap the local Parquet path for `abfss://`
and the PySpark code runs unchanged on a cluster.

## 5. Links

- **Live demo:** **https://marketlens-nsw.vercel.app**
- **Code:** this repository — `engine/` (Python/Spark) · `web/` (Next.js) · `code.ipynb` (original assignment)
- **Full write-up:** [`CLAUDE.md`](CLAUDE.md) — business problem, architecture, every decision, honest results.
- **Screenshots:** [`results/`](results/)

---

## How to run

### Engine (Python 3.13 · Java 17)
```bash
cd engine
make setup          # venv + PySpark 4 + scikit-learn + duckdb
make all            # etl → features → train → forecast → anomaly → export
```
Requires `dataset/nsw_property_price.csv` (607 MB, not committed — see below).

### Product (Node 22)
```bash
cd web
npm install
npm run dev         # http://localhost:3000
npm run build       # static production build
```

### Dataset
`nsw_property_price.csv` is too large for GitHub. Download from the
[Google Drive folder](https://drive.google.com/drive/folders/1KLeostFlB2TuaruxM9fQLC62fGLyLftC?usp=drive_link)
and place it in `dataset/`. The small JSON lookups are committed.

---

## Origin

Built on Deekshita Sridhar's Monash **FIT5202** big-data assignment (`code.ipynb`), which used
PySpark RDDs / DataFrames / Spark SQL for descriptive analysis. MarketLens productionizes that
cleaning logic and adds the predictive model, forecast, anomaly layer, and web product.
_Data is a remix of real-world NSW data with synthetic personal fields; the model is a simple,
explainable baseline, not a production valuation engine._
