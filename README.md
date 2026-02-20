# FIT5202 2025 S2 Assignment 1 — Analysing Australian Property Market Data

Big Data assignment using **Apache Spark (PySpark)** to analyse NSW property market data with RDDs, DataFrames, and Spark SQL.

## Repository structure

```
Assignment 1/
├── README.md           # This file
├── code.ipynb          # Main Jupyter notebook (all parts)
└── dataset/            # Input data
    ├── nsw_property_price.csv
    ├── council.json
    ├── property_purpose.json
    └── zoning.json
```

## Prerequisites

- **Python** 3.8+
- **PySpark** (`pip install pyspark`)
- **Jupyter** (for the notebook): `pip install jupyter` or use JupyterLab

## Setup

1. **Clone the repo**
   ```bash
   git clone <your-repo-url>
   cd "Assignment 1"
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install pyspark jupyter matplotlib pandas
   ```

4. **Data**
   - Place the assignment datasets in the `dataset/` folder so that paths in the notebook resolve to:
     - `dataset/nsw_property_price.csv`
     - `dataset/council.json`
     - `dataset/property_purpose.json`
     - `dataset/zoning.json`
   - If your course provides the data elsewhere, download it and adjust the paths in the notebook if needed.

## How to run

1. Start Jupyter:
   ```bash
   jupyter notebook
   ```
   or open `code.ipynb` in VS Code / Cursor.

2. Open `code.ipynb` and run all cells (Cell → Run All), or run section by section.

3. Spark runs locally with 4 cores (`local[4]`). No Docker or cluster required.

## Assignment parts (summary)

| Part | Content |
|------|--------|
| **Part 1** | RDDs: load CSV/JSON, partitioning, date UDF, sales-by-month query |
| **Part 2** | DataFrames: schema, area_sqm, purpose classification, value gain, seasonal median price plot, correlation exploration |
| **Part 3** | Same complex query implemented in two of: RDD, DataFrame, Spark SQL; timing and comparison |

## Notes

- Timezone is set to **Australia/Melbourne** in the Spark config.
- If `nsw_property_price.csv` is very large and you prefer not to commit it, add `dataset/*.csv` to `.gitignore` and document in this README where to obtain the file.

## License

Course assignment — FIT5202, Monash University.
