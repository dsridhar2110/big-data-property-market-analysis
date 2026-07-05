# MarketLens — Project Context (CLAUDE.md)

> Single source of truth for this repository. Read this first. It captures the business
> problem, the locked decisions, the architecture, the build plan, how to run each stage,
> the honest results, and the current status.
>
> **What this repo started as:** Deekshita's Monash **FIT5202 Assignment 1** — a PySpark
> big-data analysis of the NSW property market (`code.ipynb`). That notebook is kept as-is;
> it is the credibility floor ("I can process big data at scale").
>
> **What we are turning it into:** an end-to-end, deployable **property-market intelligence
> product** — big-data ETL → predictive model → forecast → anomaly flag → a clickable
> web dashboard — built to be defensible in the **Siemens Healthineers Data Scientist —
> Customer Service (R&D)** interview and presentable to technical, business, and CXO audiences.

---

## 0. What this is (in one paragraph)

**MarketLens** takes ~4.85 million real-shaped NSW property sales transactions (a 607 MB
CSV + council/purpose/zoning lookups), cleans and joins them at scale with **PySpark**,
and turns them into three stakeholder-facing outputs: (1) a **fair-price prediction** for a
property given its location, type, size and zoning; (2) a **median-price trend + simple
forward forecast** by market segment; and (3) a **mispricing/anomaly flag** for transactions
that sold far from their model-predicted fair value. The result is presented as a **Next.js
"Market Command Center"** — a web product a non-technical stakeholder can click and read.
It is an **independent portfolio/interview project**; the dataset is a Monash-provided remix
of real-world data with synthetic personal fields (disclosed).

---

## 1. Why this exists (the objective)

Built to prepare Deekshita for **Data Scientist — Customer Service (R&D), Siemens
Healthineers** (predictive analytics over machine logs / notification data). The JD's
headline asks are **predictive & forecasting models, PySpark/Parquet at scale, SQL,
deployment, dashboards, and explaining data science to non-technical stakeholders.**

**The transferable-skill thesis (say this in the interview):** *property transactions are
structurally the same as machine logs* — high-volume event data where you cleanse at scale,
build a predictive model on top, and hand the insight to people who don't read code.
MarketLens rehearses that exact pipeline shape end to end.

**Locked decisions (do not relitigate mid-build):**
- **Hero outputs (kept deliberately basic & explainable — 1-week build):**
  1. **Prediction** — regression for fair sale price.
  2. **Forecast** — median price trend by segment + a simple forward projection.
  3. **Anomaly** — mispricing flag = large residual between predicted and actual price
     (reuses the price model; one model drives two outputs — easy to explain).
- **Product stack:** **Next.js (static) + shadcn**, reading precomputed JSON. Same proven
  pattern as `fleet-pulse` (Python engine → JSON → static site → Vercel). Most reliable demo.
- **Data:** full **607 MB / 4.85M rows**, run through Spark **once** to prove scale, then a
  cached Parquet **sample** for fast day-to-day iteration. Data is real (present locally).
- **Deploy:** local dev **+ a public Vercel link** to send ahead of the interview.
- **Model choice:** simple, defensible sklearn model (gradient-boosted / linear baseline) —
  **not** deep learning. She must be able to defend every choice.

**Open questions (for the coordinator):**
- Final product name (MarketLens is a placeholder).
- Public Vercel deploy needs her `dsridhar2110` + Vercel accounts (git is currently on a
  different account — see §4 of the workspace CLAUDE.md).

---

## 2. The business problem

Property is Australia's largest asset class, yet pricing is still driven by anecdote and
one-off agent appraisals. Three parties lose from bad price signal:
- **Buyers/investors** — overpay, or miss undervalued stock; no scalable way to sanity-check a price.
- **Lenders/valuers** — need a fast, defensible "is this sale price reasonable?" check across millions of records.
- **Analysts/regulators** — want segment-level trend and anomaly signal, not a spreadsheet per suburb.

**The product's job:** turn millions of raw transactions into (a) a fair-price estimate,
(b) a readable trend/forecast per segment, and (c) a short, ranked **worklist of the most
mispriced transactions** worth a human second look.

---

## 3. Repository layout

```
big-data-property-market-analysis/
├── CLAUDE.md                  ← this file (master context)
├── code.ipynb                 ← ORIGINAL FIT5202 assignment (kept — the big-data proof)
├── Project Description.pdf     ← the assignment brief
├── README.md                  ← original assignment readme (case-study README added later)
├── dataset/                   ← input data (607MB CSV gitignored; JSON lookups committed)
│   ├── nsw_property_price.csv     ← 4.85M rows (NOT committed — too large)
│   ├── council.json · property_purpose.json · zoning.json
├── engine/                    ← NEW: productionized Python/Spark pipeline
│   ├── .venv/                     ← Python 3.13 venv (gitignored)
│   ├── requirements.txt           ← pyspark 4, scikit-learn, duckdb, pandas, matplotlib
│   ├── Makefile                   ← one target per stage; sets JAVA_HOME + Spark env
│   ├── src/
│   │   ├── etl_spark.py            ← Spark: clean + unify area_sqm + classify purpose + join → Parquet
│   │   ├── features.py            ← model-ready feature frame (+ cached sample)
│   │   ├── train_price.py         ← fair-price regression + honest metrics + charts
│   │   ├── forecast.py            ← segment median trend + simple forward projection
│   │   ├── anomaly.py             ← mispricing flag from price-model residuals
│   │   └── export_web.py          ← writes JSON artifacts into web/public/data
│   └── data/                      ← generated (gitignored): parquet, model, metrics, charts
└── web/                       ← NEW: Next.js dashboard (the clickable product)
    ├── public/data/               ← precomputed JSON the UI reads
    └── src/                       ← app/ (pages), components/, lib/
```

---

## 4. Architecture & data flow

```
dataset/*.csv,*.json
      │
      ▼
etl_spark.py  ──►  engine/data/clean/property.parquet   (cleaned, joined, area_sqm, purpose class)
      │            [PySpark over the full 4.85M rows — the "scale" proof]
      ▼
features.py   ──►  engine/data/features.parquet  +  features_sample.parquet  (fast iteration)
      │
      ▼
train_price.py ──► engine/data/app/{price_model.pkl, metrics.json, charts/*.png}
forecast.py    ──► engine/data/app/forecast.json
anomaly.py     ──► engine/data/app/anomalies.parquet   (residual-based mispricing worklist)
      │
      ▼
export_web.py ──►  web/public/data/{overview.json, model.json, forecast.json, anomalies.json, segments/*.json}
      │
      ▼
Next.js (web/)  reads JSON at build time  ──►  static site  ──►  Vercel (public link)
```

**Design principle:** Spark does the heavy, million-row ETL (the JD skill). The model trains
on a compact feature frame in **pandas/scikit-learn** (fast, explainable). The web app is
**fully static** — it runs no Python or Spark; it only reads precomputed JSON.

### Tech-stack mapping to the Siemens JD (say this proactively)
| JD / Siemens stack | MarketLens uses | Why it maps |
|---|---|---|
| Machine logs, Parquet, big data | 4.85M-row CSV → partitioned Parquet via PySpark | same volume/format/partition thinking |
| PySpark / Azure Databricks | PySpark 4 (local mode) | identical DataFrame/SQL code, runs unmodified on a cluster |
| SQL / Kusto / Snowflake | Spark SQL + DuckDB over Parquet | same analytical SQL over columnar data |
| Predictive / forecasting models | fair-price regression + median trend forecast | the JD's headline ask |
| Anomaly in operational data | residual-based mispricing flag | "find the records worth a human look" |
| Dashboards / visualisation | Next.js "Market Command Center" | stakeholder-facing product, not a notebook |
| Deployment, monitoring | static build + Vercel; retrain = one Make target | reproducible, redeployable pipeline |
| NLP / Neo4j / Agentic AI | roadmapped, not built | honest future work — do NOT over-claim |

---

## 5. Data — touchpoints & honest notes

- **Source:** Monash FIT5202 dataset — a **remix of real-world NSW property data** with
  synthetic personal fields (name/dob/etc). Disclose this; do not claim it's a live registry feed.
- **Grain:** one row per **sale transaction**; a property (`property_id`) can sell multiple times.
- **Key columns:** `purchase_price` (target), `property_type`, `area`+`area_type`,
  `post_code`, `council_id`, `purpose_id`, `zone_id`, `iso_contract_date`, `iso_settlement_date`.
- **Cleaning (productionized from `code.ipynb`, her own logic):**
  - Drop rows where `purpose_id`/`council_id` is null/empty/0.
  - **`area_sqm`** = unify units: H×10000 (hectare), A×4000 (acre), M×1 (sqm).
  - **Purpose class** = keyword rules on `primary_purpose` (Residence/Industrial/Farm/Vacant
    Land/Commercial/Others).
  - Join `council`, `property_purpose`, `zoning` lookups by id → human-readable names.
  - Parse ISO dates → year/month/season (Spring Sep-Nov, Summer Dec-Feb, Autumn Mar-May, Winter Jun-Aug).
- **Known data reality (from her EDA):** `area` correlates only **weakly** with price —
  **location (post_code/council) and property type dominate.** The model must lean on those.
  This is a defensible finding, not a bug.

---

## 6. Model / analysis — spec & honest results

- **Prediction:** `purchase_price` regression. Log-price target (prices are right-skewed).
  Features: location (post_code/council), property_type, purpose class, zoning, area_sqm,
  contract year/month/season. Model: gradient-boosted trees (handles non-linear location
  effects, robust to skew) with a **linear baseline** for honesty. Report **MAE, median
  absolute % error, R²**, and **error broken down by price band & segment** (not one vanity number).
- **Forecast:** median price by segment (e.g. council × property type) over time + a **simple
  forward projection** (trend/linear). Deliberately basic and explainable, not a heavy TS model.
- **Anomaly / mispricing:** flag transactions where |actual − predicted| (or % residual) is
  large → a ranked worklist. One sentence to defend it: *"an anomaly here is a sale far from
  the model's fair-price estimate — worth a human second look, never an automatic decision."*
- **Honesty guardrails:** property price is genuinely noisy; **R² in the ~0.5–0.7 range is
  the believable zone.** If it looks near-perfect, something leaked (e.g. using settlement
  data unavailable at contract time).

### Results (test window 2022–2024, unseen) — honest, defensible
Trained on 523,683 sales (≤2021), tested on 40,099 unseen 2022–2024 sales.

| Metric | MarketLens model | Location-median baseline | Reading |
|---|---|---|---|
| Median abs. % error | **22.4%** | 52.9% | typical prediction within ~22% of the sale price |
| Median abs. error | **$178,700** | $430,000 | central-tendency $ error (MAE is tail-inflated) |
| R² (log price) | **0.587** | −0.532 | believable zone; baseline fails out-of-time |
| Error by band | 17% ($500K–$1M) · 31% (<$500K) · 33% ($2M+) | — | tightest in the liquid core |
| Top drivers | location (post code), land size, council, zoning | — | confirms the EDA: location dominates |

**Why the baseline fails:** it predicts each post code × type's historical (≤2021) median and
can't extrapolate the 2021→2023 price rise; the model can, because sale-year is a feature.

**Anomaly / mispricing:** scored 323,332 sales (2022+); **11.5% flagged** beyond ±75% (≈3× the
model's typical error). Top flags are recognizable premium suburbs (Darling Point, Rose Bay,
Randwick) "sold" at ~90% below fair value — non-arms-length transfers / data errors, exactly
what a valuer would pull for review.

**Forecast:** NSW house median $362K (2005) → $922K (2023); simple linear projection → ~$992K by 2025.

---

## 7. The product (web/)

- **Stack:** Next.js (App Router) · React · Tailwind · shadcn/ui · Recharts · static export.
- **Screens (planned):**
  - **Market Command Center (`/`)** — KPI cards (transactions, median price, YoY, #flagged) +
    a searchable/filterable segment table.
  - **Price Explorer** — pick location/type/size → model's fair-price estimate + drivers.
  - **Trends** — median price trend + forward forecast per segment (charts).
  - **Mispricing worklist** — ranked table of the most over/under-priced transactions.
- **Data:** read at build time from `web/public/data/*`. Fully static; no server.

---

## 8. The build plan (1 week — touchpoint per day)

| Day | Phase | Deliverable | Status |
|---|---|---|---|
| **1** | **Pre-flight + framing** | venv + PySpark + Java verified on full data; CLAUDE.md; decisions locked. | ✅ Done |
| **2** | **Engine: ETL** | `etl_spark.py` → clean joined Parquet over 4.85M rows; `features.py` + sample. | 🚧 Next |
| **3** | **Model** | `train_price.py` (fair-price regression + honest metrics + charts). | ⬜ |
| **4** | **Forecast + anomaly** | `forecast.py`, `anomaly.py`; `export_web.py` → JSON. | ⬜ |
| **5** | **Product** | Next.js Command Center + Price Explorer + Trends + worklist. | ⬜ |
| **6** | **Deploy + case study** | Vercel public link; five-part README + money-shot charts. | ⬜ |
| **7** | **Rehearse** | Fresh-run check, rehearse the stakeholder + technical narratives. | ⬜ |

---

## 9. How to run

### Prerequisites (macOS — verified on this machine)
- **Python 3.13** (Homebrew) · venv at `engine/.venv`
- **Java 17** — `/opt/homebrew/opt/openjdk@17` (PySpark needs it)
- **Node 22** (for `web/`)

### Engine (engine/)
The Makefile sets `JAVA_HOME`, `PYSPARK_PYTHON`, `PYSPARK_DRIVER_PYTHON`. Spark workers MUST
use the venv Python (not system 3.9).
```bash
cd engine
make setup      # create venv + install requirements (done)
make etl        # PySpark clean + join over full 607MB → data/clean/property.parquet
make features   # model-ready feature frame + cached sample
make train      # fair-price model + metrics + charts
make forecast   # segment trend + forward projection
make anomaly    # mispricing worklist
make export     # → web/public/data/*.json
```
Manual env (running scripts directly, not via make):
```bash
export JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export PYSPARK_PYTHON=$PWD/.venv/bin/python PYSPARK_DRIVER_PYTHON=$PWD/.venv/bin/python
```

### Product (web/)
```bash
cd web
npm install
npm run dev      # local dev
npm run build    # static build (reads public/data at build time)
```
**Regeneration order after any data/model change:** `make etl → features → train → forecast
→ anomaly → export`, then rebuild `web/`.

---

## 10. Key facts & guardrails

- **Don't over-claim.** "A remix of real NSW data with synthetic personal fields"; the model
  is "a simple, explainable baseline," not a production valuation engine.
- **Metrics too good = red flag.** Property price is noisy; near-perfect R² means leakage.
- **No autonomous decisions.** The anomaly flag is a human-in-the-loop worklist, never an
  automatic reject — same regulatory posture the Siemens role expects.
- **Every choice is defensible.** Log-price (skew), trees over deep learning (tabular, few
  features, explainability), location-first features (her own correlation finding).
- **Honesty close:** *"With more time I'd add richer location features (geo, distance to CBD),
  proper time-series forecasting, and monitoring for drift — but the pipeline shape is exactly
  what a production system needs."*

## 11. Current status & next steps

- **Pre-flight:** ✅ Python 3.13 venv, PySpark 4.0, Java 17 verified. Reads all 4.85M rows.
- **Engine:** ✅ built + run end-to-end. `make etl` → 4.82M clean rows (150MB Parquet) in ~35s;
  `features` → 4.70M + 564K sample; `train` → model + metrics + 4 charts; `forecast` + `anomaly`
  + `export` → all JSON in `web/public/data`. Full pipeline: `make all`.
- **Product:** ✅ Next.js 16 app, 4 pages (Command Center / Trends / Mispricing / Model),
  builds static, verified rendering locally at `localhost:4123` (screenshots captured).
- **Deploy:** ✅ **live at https://marketlens-nsw.vercel.app** (Vercel, project `marketlens-nsw`
  under the coordinator's account `shamanths-projects`; public, no login wall). Local also runs.
- **Case study:** ✅ five-part README written (README.md).
- **Git:** original repo cloned; new work untracked. `gh` currently on the wrong account
  (mkshamanth93-byte) — must switch to **dsridhar2110** before pushing (§1).

### Immediate next steps
1. Deploy `web/` to Vercel (root dir `web/`) for a public send-ahead link.
2. `gh auth login` as dsridhar2110; commit + push (engine + web + README; data stays gitignored).
3. Rehearse the 3-min walkthrough (Command Center → Model defensibility → Mispricing demo).

## 12. Related context (candidate)

Deekshita: 7 yrs enterprise software/service delivery (OpenText ECM; a $1.5M FIFA WC 2022
programme) + MSc Data Science (Monash, Jan 2026). Strong Python (pandas, scikit-learn), SQL,
PySpark; this project is her end-to-end predictive + full-stack proof for the Siemens role.
Narrative: *"I've lived the enterprise-service side; here's the data-science pipeline for your
exact problem, built and deployed."*
