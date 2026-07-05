"""
MarketLens — Stage 3: fair-price prediction model.

Predicts a property's sale price from location, type, size, zoning and time.
Deliberately simple and explainable:
  - target        : log(price)   (prices are right-skewed; log stabilises the loss)
  - split         : TEMPORAL     (train <= 2021, test >= 2022) — never train on the future
  - location      : target-encoded post_code (smoothed historical median) + council category
  - model         : XGBoost (gradient-boosted trees) with L1 (reg_alpha) + L2 (reg_lambda)
                    regularization to control overfitting; native categorical + missing-value
                    handling (units have no land area)
  - explainability: SHAP values (XGBoost's built-in TreeSHAP) — which features move the price
  - baseline      : location-median (median price by post_code x property_type) — the honest
                    bar the model must beat.

Writes: data/app/price_model.pkl, data/app/metrics.json, data/app/charts/*.png
"""
from __future__ import annotations
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import mean_absolute_error, r2_score

ENGINE_DIR = Path(__file__).resolve().parents[1]
SAMPLE = ENGINE_DIR / "data" / "features_sample.parquet"
APP = ENGINE_DIR / "data" / "app"
CHARTS = APP / "charts"

CAT_COLS = ["property_type", "zoning", "purpose_class", "season", "council_id"]
NUM_COLS = ["area_sqm", "contract_year", "contract_month", "postcode_te"]
SMOOTHING = 50            # target-encoding shrinkage toward the global mean

TEAL, SLATE, AMBER = "#0d9488", "#334155", "#d97706"

PRETTY = {"postcode_te": "Location (post code)", "council_id": "Council",
          "property_type": "Property type", "area_sqm": "Land area (sqm)",
          "contract_year": "Sale year", "contract_month": "Sale month",
          "zoning": "Zoning", "purpose_class": "Purpose", "season": "Season"}


def target_encode(train: pd.DataFrame, col: str, global_mean: float) -> pd.Series:
    agg = train.groupby(col)["log_price"].agg(["mean", "count"])
    return (agg["mean"] * agg["count"] + global_mean * SMOOTHING) / (agg["count"] + SMOOTHING)


def as_categoricals(df: pd.DataFrame, cat_levels: dict) -> pd.DataFrame:
    """Encode categoricals with EXPLICIT saved levels so train / test / scoring all share
    the same category codes (otherwise XGBoost sees different codes at scoring time)."""
    for c, levels in cat_levels.items():
        df[c] = pd.Categorical(df[c].astype("string").fillna("NA"), categories=levels)
    return df


def med_ape(actual: np.ndarray, pred: np.ndarray) -> float:
    return float(np.median(np.abs(actual - pred) / actual) * 100)


def main() -> None:
    t0 = time.time()
    CHARTS.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(SAMPLE)
    df = df.dropna(subset=["log_price", "post_code", "property_type", "contract_year"])
    print(f"[train] sample rows: {len(df):,}  years {int(df.contract_year.min())}-{int(df.contract_year.max())}")

    # -- temporal split -------------------------------------------------------
    train = df[df.contract_year <= 2021].copy()
    test = df[df.contract_year >= 2022].copy()
    print(f"[train] train (<=2021): {len(train):,}   test (>=2022): {len(test):,}")

    # -- location target-encoding (fit on TRAIN only, no leakage) -------------
    global_mean = train["log_price"].mean()
    te_map = target_encode(train, "post_code", global_mean)
    for part in (train, test):
        part["postcode_te"] = part["post_code"].map(te_map).fillna(global_mean)

    # -- explicit category levels (from train) so codes are stable everywhere -
    cat_levels = {c: sorted(train[c].astype("string").fillna("NA").unique().tolist())
                  for c in CAT_COLS}
    train = as_categoricals(train, cat_levels)
    test = as_categoricals(test, cat_levels)

    X_tr, y_tr = train[CAT_COLS + NUM_COLS], train["log_price"].to_numpy()
    X_te, y_te = test[CAT_COLS + NUM_COLS], test["log_price"].to_numpy()
    actual = np.exp(y_te)

    # -- XGBoost with L1 + L2 regularization ----------------------------------
    model = xgb.XGBRegressor(
        n_estimators=450, learning_rate=0.07, max_depth=6,
        subsample=0.85, colsample_bytree=0.85,
        reg_alpha=0.1,        # L1 regularization
        reg_lambda=1.0,       # L2 regularization
        tree_method="hist", enable_categorical=True,
        random_state=42, n_jobs=4,
    )
    model.fit(X_tr, y_tr)
    pred = np.exp(model.predict(X_te))
    print(f"[train] XGBoost fit in {time.time()-t0:.1f}s")

    # -- baseline: location median (post_code x property_type) ---------------
    loc_med = train.groupby(["post_code", "property_type"], observed=True)["log_price"].median()
    gmed = train["log_price"].median()
    key = list(zip(test["post_code"], test["property_type"].astype("string")))
    base = np.exp(np.array([loc_med.get((pc, pt), gmed) for pc, pt in key]))

    # -- metrics --------------------------------------------------------------
    def block(name, p):
        return {"name": name,
                "mae": round(float(mean_absolute_error(actual, p))),
                "medae": round(float(np.median(np.abs(actual - p)))),
                "med_ape": round(med_ape(actual, p), 1),
                "r2_log": round(float(r2_score(y_te, np.log(p))), 3),
                "r2_price": round(float(r2_score(actual, p)), 3)}

    m_model, m_base = block("MarketLens model", pred), block("Location-median baseline", base)
    print(f"[train] MODEL   MedAPE={m_model['med_ape']}%  MAE=${m_model['mae']:,}  R2(log)={m_model['r2_log']}")
    print(f"[train] BASELINE MedAPE={m_base['med_ape']}%  MAE=${m_base['mae']:,}  R2(log)={m_base['r2_log']}")

    # -- error by segment -----------------------------------------------------
    test = test.assign(pred=pred, ape=np.abs(actual - pred) / actual * 100)
    by_type = {str(k): round(float(v), 1)
               for k, v in test.groupby("property_type", observed=True)["ape"].median().items()}
    bands = [(50_000, 500_000, "<$500K"), (500_000, 1_000_000, "$500K-$1M"),
             (1_000_000, 2_000_000, "$1M-$2M"), (2_000_000, 20_000_000, "$2M+")]
    by_band = {}
    for lo, hi, lbl in bands:
        seg = test[(actual >= lo) & (actual < hi)]
        if len(seg):
            by_band[lbl] = {"med_ape": round(float(seg["ape"].median()), 1), "n": int(len(seg))}

    # -- SHAP importance (XGBoost native TreeSHAP) ----------------------------
    sub = test.sample(min(15000, len(test)), random_state=1)
    dmat = xgb.DMatrix(sub[CAT_COLS + NUM_COLS], enable_categorical=True)
    contribs = model.get_booster().predict(dmat, pred_contribs=True)   # (n, n_feat+1); last col = bias
    mean_abs_shap = np.abs(contribs[:, :-1]).mean(axis=0)
    feat_names = CAT_COLS + NUM_COLS
    order = np.argsort(mean_abs_shap)[::-1]
    importances = [{"feature": PRETTY.get(feat_names[i], feat_names[i]),
                    "importance": round(float(mean_abs_shap[i]), 4)} for i in order]

    metrics = {
        "n_train": int(len(train)), "n_test": int(len(test)),
        "test_years": "2022-2024", "target": "log(price)", "algo": "XGBoost",
        "regularization": "L1 (alpha=0.1) + L2 (lambda=1.0)",
        "model": m_model, "baseline": m_base,
        "med_ape_by_type": by_type, "med_ape_by_band": by_band,
        "features": {"categorical": CAT_COLS, "numeric": NUM_COLS},
        "importances": importances,
    }
    APP.mkdir(parents=True, exist_ok=True)
    (APP / "metrics.json").write_text(json.dumps(metrics, indent=2))

    joblib.dump({"model": model, "te_map": te_map, "global_mean": global_mean,
                 "cat_cols": CAT_COLS, "num_cols": NUM_COLS, "cat_levels": cat_levels,
                 "loc_med": loc_med, "gmed": gmed}, APP / "price_model.pkl")

    _chart_pred_actual(actual, pred)
    _chart_ape_hist(test["ape"].to_numpy())
    _chart_importance(importances)
    _chart_band(by_band)
    print(f"[train] wrote metrics + model + charts. DONE in {time.time()-t0:.1f}s")


def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=13, fontweight="bold", color=SLATE)
    ax.set_xlabel(xlabel, fontsize=10, color=SLATE)
    ax.set_ylabel(ylabel, fontsize=10, color=SLATE)
    ax.grid(True, alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _chart_pred_actual(actual, pred):
    fig, ax = plt.subplots(figsize=(6.5, 6))
    idx = np.random.RandomState(0).choice(len(actual), min(6000, len(actual)), replace=False)
    ax.scatter(actual[idx] / 1e6, pred[idx] / 1e6, s=6, alpha=0.25, color=TEAL, edgecolors="none")
    lim = np.percentile(actual, 99) / 1e6
    ax.plot([0, lim], [0, lim], color=AMBER, lw=1.5, ls="--", label="perfect prediction")
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    _style(ax, "Predicted vs actual sale price (test set)", "Actual ($M)", "Predicted ($M)")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(CHARTS / "pred_vs_actual.png", dpi=130); plt.close(fig)


def _chart_ape_hist(ape):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.hist(np.clip(ape, 0, 100), bins=40, color=TEAL, alpha=0.85)
    ax.axvline(np.median(ape), color=AMBER, lw=2, label=f"median = {np.median(ape):.1f}%")
    _style(ax, "Absolute % error distribution (test set)", "Absolute % error", "Transactions")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(CHARTS / "ape_hist.png", dpi=130); plt.close(fig)


def _chart_importance(importances):
    top = importances[:8][::-1]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh([d["feature"] for d in top], [d["importance"] for d in top], color=TEAL)
    _style(ax, "What drives the prediction (SHAP values)", "Mean |SHAP| — impact on log-price", "")
    fig.tight_layout(); fig.savefig(CHARTS / "importance.png", dpi=130); plt.close(fig)


def _chart_band(by_band):
    labels = list(by_band.keys())
    vals = [by_band[l]["med_ape"] for l in labels]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.bar(labels, vals, color=TEAL)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.3, f"{v}%", ha="center", fontsize=9, color=SLATE)
    _style(ax, "Median % error by price band", "Price band", "Median abs % error")
    fig.tight_layout(); fig.savefig(CHARTS / "ape_by_band.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
