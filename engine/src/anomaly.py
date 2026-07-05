"""
MarketLens — Stage 4b: mispricing / anomaly flags.

An "anomaly" here is a transaction that sold far from the model's predicted FAIR price.
It reuses the price model from train_price.py (one model, two products) and is framed as a
human-in-the-loop WORKLIST, never an automatic decision:

    residual_pct = (actual - predicted) / predicted * 100
      >0  -> sold ABOVE model's fair estimate (potentially overpaid)
      <0  -> sold BELOW model's fair estimate (potential bargain / data issue)

Scores recent transactions (>= 2022 — the ones worth reviewing) and writes a ranked
worklist. Writes: data/app/anomalies.json
"""
from __future__ import annotations
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ENGINE_DIR = Path(__file__).resolve().parents[1]
FEATURES = ENGINE_DIR / "data" / "features.parquet"
APP = ENGINE_DIR / "data" / "app"

SCORE_FROM_YEAR = 2022        # review recent sales only
FLAG_PCT = 75.0               # |residual| beyond this is "flagged" (~3x median error,
                              # i.e. clearly outside the model's normal uncertainty)
MIN_PRICE = 200_000          # avoid tiny-denominator noise on very cheap records
TOP_N = 150                   # worklist size per direction


def main() -> None:
    t0 = time.time()
    bundle = joblib.load(APP / "price_model.pkl")
    model, te_map = bundle["model"], bundle["te_map"]
    gmean, cat_cols, num_cols = bundle["global_mean"], bundle["cat_cols"], bundle["num_cols"]
    cat_levels = bundle["cat_levels"]

    df = pd.read_parquet(FEATURES, columns=[
        "property_id", "purchase_price", "property_type", "post_code", "council_id",
        "zoning", "purpose_class", "area_sqm", "contract_year", "contract_month",
        "season", "contract_date", "address"])
    df = df[(df.contract_year >= SCORE_FROM_YEAR) & (df.purchase_price >= MIN_PRICE)].copy()
    print(f"[anomaly] scoring {len(df):,} transactions from {SCORE_FROM_YEAR}+")

    # rebuild the exact feature frame the model was trained on — use the SAVED category
    # levels so category codes match training (else XGBoost scores the wrong codes)
    df["postcode_te"] = df["post_code"].map(te_map).fillna(gmean)
    for c in cat_cols:
        df[c] = pd.Categorical(df[c].astype("string").fillna("NA"), categories=cat_levels[c])
    X = df[cat_cols + num_cols]

    df["predicted"] = np.exp(model.predict(X))
    df["residual_pct"] = (df["purchase_price"] - df["predicted"]) / df["predicted"] * 100
    df["abs_residual"] = df["residual_pct"].abs()

    n_flag = int((df["abs_residual"] >= FLAG_PCT).sum())
    print(f"[anomaly] flagged {n_flag:,} / {len(df):,} beyond +/-{FLAG_PCT:.0f}%  "
          f"({n_flag/len(df)*100:.1f}%)")

    def worklist(sub: pd.DataFrame) -> list[dict]:
        out = []
        for _, r in sub.iterrows():
            out.append({
                "property_id": int(r.property_id),
                "address": (r.address or "").strip()[:60] or "—",
                "post_code": r.post_code,
                "property_type": str(r.property_type),
                "date": str(r.contract_date)[:10],
                "actual": round(float(r.purchase_price)),
                "predicted": round(float(r.predicted)),
                "residual_pct": round(float(r.residual_pct), 1),
            })
        return out

    over = df.sort_values("residual_pct", ascending=False).head(TOP_N)
    under = df.sort_values("residual_pct", ascending=True).head(TOP_N)

    payload = {
        "scored_from_year": SCORE_FROM_YEAR,
        "n_scored": int(len(df)),
        "flag_pct": FLAG_PCT,
        "n_flagged": n_flag,
        "pct_flagged": round(n_flag / len(df) * 100, 1),
        "overpriced": worklist(over),        # sold above fair value
        "underpriced": worklist(under),      # sold below fair value
    }
    APP.mkdir(parents=True, exist_ok=True)
    (APP / "anomalies.json").write_text(json.dumps(payload, indent=2))
    print(f"[anomaly] top overpriced: {over.iloc[0].residual_pct:+.0f}% | "
          f"top underpriced: {under.iloc[0].residual_pct:+.0f}%. DONE in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
