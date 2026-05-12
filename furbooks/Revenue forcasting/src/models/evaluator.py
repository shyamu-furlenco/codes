"""Evaluation utilities for revenue forecasting models."""

import pandas as pd
import numpy as np
from src.utils.logging import get_logger

logger = get_logger(__name__)


def mape(actual: pd.Series, predicted: pd.Series) -> float:
    """Mean Absolute Percentage Error (0-100 scale)."""
    mask = actual != 0
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)


def evaluate(
    model_name: str,
    actual: pd.DataFrame,
    predictions: pd.DataFrame,
    target_mape: float = 8.0,
) -> dict:
    """Compare predictions against actuals; return metrics dict.

    Args:
        model_name:  Label for the model.
        actual:      DataFrame with [month, mrr].
        predictions: DataFrame with [month, predicted_mrr].
        target_mape: Pass/fail threshold.
    """
    merged = actual[["month", "mrr"]].merge(predictions[["month", "predicted_mrr"]], on="month")
    merged["abs_pct_err"] = np.abs(merged["mrr"] - merged["predicted_mrr"]) / merged["mrr"] * 100

    result = {
        "model":      model_name,
        "mape":       round(mape(merged["mrr"], merged["predicted_mrr"]), 4),
        "mae":        round(float(np.mean(np.abs(merged["mrr"] - merged["predicted_mrr"]))), 2),
        "n_months":   len(merged),
        "passes":     False,
        "per_month":  merged[["month", "mrr", "predicted_mrr", "abs_pct_err"]].to_dict("records"),
    }
    result["passes"] = result["mape"] <= target_mape

    status = "PASS" if result["passes"] else "FAIL"
    logger.info("[%s] %s  MAPE=%.2f%%  MAE=₹%.0f", status, model_name, result["mape"], result["mae"])
    return result


def compare(results: list[dict]) -> pd.DataFrame:
    """Rank models by MAPE and return a summary DataFrame."""
    rows = [{"model": r["model"], "mape": r["mape"], "mae": r["mae"],
             "passes": r["passes"], "n_months": r["n_months"]} for r in results]
    return pd.DataFrame(rows).sort_values("mape").reset_index(drop=True)
