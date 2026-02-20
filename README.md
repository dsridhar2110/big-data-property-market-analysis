# FIT5202 2025 S2 Assignment 1 — Analysing Australian Property Market Data

Big Data assignment using **Apache Spark (PySpark)** to analyse NSW property market data with RDDs, DataFrames, and Spark SQL.

## Repository structure

```
Assignment 1/
├── README.md           # This file
├── requirements.txt
├── code.ipynb          # Main Jupyter notebook (all parts)
└── dataset/            # Input data (see Dataset section below)
    ├── nsw_property_price.csv   # NOT in repo — download separately
    ├── council.json
    ├── property_purpose.json
    └── zoning.json
```

**Note:** `nsw_property_price.csv` is too large for GitHub and is not included in this repo. You must download it separately and place it in `dataset/` (see [Dataset](#dataset) below).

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

4. **Dataset** (see [Dataset](#dataset) section below for the large CSV)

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

## Dataset

The large file **`nsw_property_price.csv`** (607 MB) is not stored in this repository due to GitHub file size limits. The small JSON files are included in the repo.

**Download the full dataset from Google Drive:**

- **[bigdata_dataset — Google Drive](https://drive.google.com/drive/folders/1KLeostFlB2TuaruxM9fQLC62fGLyLftC?usp=drive_link)**  
  Contains: `nsw_property_price.csv`, `council.json`, `property_purpose.json`, `zoning.json`

**To run the notebook:**

1. **Download** all files from the link above (or at least `nsw_property_price.csv` if you already have the JSONs from the repo).
2. **Place** them in the `dataset/` folder so you have:
   ```
   dataset/nsw_property_price.csv
   dataset/council.json
   dataset/property_purpose.json
   dataset/zoning.json
   ```
3. You can ignore the `__MACOSX` folder from the Drive zip if present.

## Notes

- Timezone is set to **Australia/Melbourne** in the Spark config.

## License

Course assignment — FIT5202, Monash University.
