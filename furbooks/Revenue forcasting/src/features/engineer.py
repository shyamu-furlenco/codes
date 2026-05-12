"""Feature engineering for revenue forecasting."""

import pandas as pd
import numpy as np
from src.utils.logging import get_logger

logger = get_logger(__name__)

_DEFAULT_LAUNCH_DATE = pd.Timestamp("2024-05-01")
LAUNCH_DATE = _DEFAULT_LAUNCH_DATE  # backwards-compatible alias


def assemble(
    mrr: pd.DataFrame,
    renewals: pd.DataFrame,
    orders: pd.DataFrame,
    future_mrr: pd.DataFrame,
    churn: pd.DataFrame | None = None,
    active_subs: pd.DataFrame | None = None,
    launch_date: pd.Timestamp = _DEFAULT_LAUNCH_DATE,
    lag_months: list[int] = [1, 2, 3],
    ewm_alpha: float = 0.3,
) -> pd.DataFrame:
    """Join raw tables and compute all forecast features.

    Args:
        mrr:         Monthly PROCESSED MRR (from extractor.fetch_mrr).
        renewals:    Monthly renewal counts (from extractor.fetch_renewals).
        orders:      Monthly new orders (from extractor.fetch_new_orders).
        future_mrr:  Already-booked FUTURE recognitions (from extractor.fetch_future_mrr).
        churn:       Optional monthly churn event counts (RENTAL only).
        active_subs: Optional monthly active billing group counts (RENTAL only).
        launch_date: Earliest date to include; pre-dates are noise.
        lag_months:  MRR lag windows to compute.
        ewm_alpha:   EWM smoothing alpha for renewal_rate and new_orders.

    Returns:
        DataFrame with one row per month, all features + target (mrr).
    """
    renewals = renewals.copy()
    renewals["renewal_rate"] = renewals["applied"] / (
        renewals["applied"] + renewals["cancelled"]
    ).replace(0, np.nan)

    df = (
        mrr
        .merge(renewals[["month", "renewal_rate", "applied", "cancelled"]], on="month", how="left")
        .merge(orders[["month", "new_orders", "cancelled_orders"]], on="month", how="left")
        .merge(future_mrr, on="month", how="left")
        .sort_values("month")
        .reset_index(drop=True)
    )

    if churn is not None:
        df = df.merge(churn[["month", "churned_items"]], on="month", how="left")

    if active_subs is not None:
        df = df.merge(active_subs[["month", "active_billing_groups"]], on="month", how="left")

    df = df[df["month"] >= launch_date].copy()

    for lag in lag_months:
        df[f"mrr_lag{lag}"] = df["mrr"].shift(lag)

    df["mrr_mom_pct"]         = df["mrr"].pct_change()
    df["renewal_rate_lag1"]   = df["renewal_rate"].shift(1)
    df["new_orders_lag1"]     = df["new_orders"].shift(1)
    df["renewal_rate_smooth"] = df["renewal_rate"].ewm(alpha=ewm_alpha, adjust=False).mean()
    df["new_orders_smooth"]   = df["new_orders"].ewm(alpha=ewm_alpha, adjust=False).mean()

    if churn is not None:
        df["churn_lag1"]   = df["churned_items"].shift(1)
        df["churn_smooth"] = df["churned_items"].ewm(alpha=ewm_alpha, adjust=False).mean()

    if active_subs is not None:
        df["active_subs_lag1"]    = df["active_billing_groups"].shift(1)
        df["active_subs_mom_pct"] = df["active_billing_groups"].pct_change()

    df["month_num"] = (
        (df["month"].dt.year - launch_date.year) * 12
        + df["month"].dt.month
        - launch_date.month
    )

    logger.info("Features assembled: %d months from %s to %s", len(df),
                df["month"].min().date(), df["month"].max().date())
    return df


def split(
    df: pd.DataFrame,
    train_end: pd.Timestamp,
    val_start: pd.Timestamp,
    current_month: pd.Timestamp,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split assembled feature frame into train and validation sets.

    Excludes the current (in-progress) month from both sets.
    """
    complete = df[df["month"] < current_month].copy()
    train = complete[complete["month"] <= train_end].copy()
    val   = complete[complete["month"] >= val_start].copy()
    logger.info("Split — train: %d months, val: %d months", len(train), len(val))
    return train, val
