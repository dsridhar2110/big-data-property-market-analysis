# MarketLens — Interview Walkthrough & Q&A Prep

> A 3-minute screen-share script + the hard questions and how to answer them.
> Goal: show you built a real predictive-analytics pipeline end-to-end, and can defend
> every decision. Business framing on top, technical depth underneath.

---

## The 30-second opener (before you share screen)

> "I took a 4.85-million-row NSW property dataset and built the same shape of system your
> team builds for machine logs: big-data ETL in PySpark, a predictive model on top, and a
> product a non-technical stakeholder can actually use. Let me show you the product first,
> then how it's built and where it breaks."

Say the honesty line early — it buys credibility:
> "It's a small model on a public dataset, not a production valuation engine — but the
> pipeline and the evaluation discipline are the real thing."

---

## The 3-minute click-path

**1. Command Center (`/`) — 40s.** Lead with business value.
- "Every number here comes from 4.85M cleaned transactions across ~700 post codes."
- Point to the KPI row: median house price and YoY, the model's typical error, and how many
  recent sales got flagged for review.
- Search a post code / toggle house vs unit in the table. "A business user never sees code —
  they browse the market."

**2. Model & Method (`/model`) — 70s. This is your technical defence.**
- The scoreboard: "22.4% median error, R² 0.587 — and it beats an honest location-median
  baseline that gets 53%."
- **Why the baseline loses** (this is the smart bit): "The baseline predicts each suburb's
  historical median and can't extrapolate the price rise. My model can, because sale-year is
  a feature — that's why the baseline goes *negative* R² out-of-time."
- Predicted-vs-actual chart: "Tight around the diagonal in the liquid market, wider at the
  extremes — exactly where you'd expect a coarse-feature model to struggle."
- Importance chart: "Location and land size dominate — which matches the exploratory analysis."
- Scroll to **Honest limitations**: "No beds/baths or condition, coarse geography, a simple
  projection. That's why it's 22%, not the ~10% of a full AVM."

**3. Mispricing (`/mispricing`) — 40s. The memorable demo.**
- "Same model, second product: flag sales far from the predicted fair price."
- Point to the top row — a **Darling Point** property 'sold' for $360K when the model says
  ~$11M. "The model knows Darling Point is worth millions, so it surfaces this as a
  non-arms-length transfer or data error — exactly what a valuer wants pulled. It's a
  human-in-the-loop worklist, never an automatic decision."

**4. Trends (`/trends`) — 20s.** "Median trend by segment with a transparent straight-line
projection, plus the fastest-growing post codes. Deliberately simple and explainable."

**Close (10s):**
> "That's the loop: big data in, a validated model, and three outputs a business acts on.
> On your real fleet, my first two weeks would be sitting with service engineers finding
> where my assumptions are wrong — that's what makes a model trustworthy."

---

## Hard questions & how to answer

**Q: How do you know you're not leaking data?**
> Time-based split — train on ≤2021, test only on 2022+. A random split would let the model
> memorise a suburb's price level. I also target-encode location on the training set only.

**Q: 22% error sounds high.**
> It's honest for the features I have — location, type, size, zoning, date. No beds, baths,
> condition, or aspect. A full AVM with those gets ~10%. If I'd reported near-zero error on
> this data, that would be the red flag — it'd mean leakage. R² 0.587 is the believable zone.

**Q: Why gradient-boosted trees, not deep learning / linear regression?**
> Tabular data, modest feature count, right-skewed target, and units with missing land area —
> trees handle non-linear location effects and native missing values, and stay explainable via
> permutation importance. Linear regression can't capture the location interactions; deep
> learning is overkill and less defensible on this size.

**Q: Why PySpark for 4.85M rows — pandas could handle that?**
> It could on this laptop, but the point is the pattern: the exact PySpark DataFrame code runs
> unchanged on Databricks against `abfss://` Parquet. I designed it to scale, not just to fit
> in memory. The model then trains on a representative sample — that's the normal big-data
> handoff.

**Q: How is "mispricing" not just model error?**
> It is model residual — I flag beyond ±75%, about 3× the typical error, so it's clearly
> outside normal uncertainty. And the flags validate: the top ones are recognisable premium
> suburbs sold for a fraction of value — real non-market transfers, not random noise.

**Q: How would you productionise / monitor this?**
> Schedule the Spark job on new registry data, retrain on a cadence, and monitor prediction
> drift and error-by-segment over time. Keep the human-in-the-loop for the anomaly worklist,
> and log override decisions to improve the flags. Nothing here drives an automatic decision.

**Q: What did you find hardest / what surprised you?**
> A data-quality trap: 31% of rows had a null area unit — I nearly dropped them, then realised
> those are *units*, which have no land area. Keying quality on property type instead of area
> kept 99.7% of the data. It's a good reminder that a "malformed" flag is often a domain fact
> you don't understand yet.

---

## One-line JD mapping (have this ready)

| They ask about | You point to |
|---|---|
| Predictive models | the fair-price regression + `/model` evaluation |
| Forecasting | the trend projection on `/trends` |
| Machine logs / anomalies | the mispricing worklist |
| PySpark / Parquet / big data | `engine/src/etl_spark.py` over 4.85M rows |
| SQL / Kusto / Snowflake | Spark SQL + DuckDB over Parquet |
| Dashboards / stakeholder comms | the whole Next.js product |
| CI/CD / reproducibility | the Makefile: `make all` rebuilds everything |
