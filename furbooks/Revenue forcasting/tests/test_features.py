"""Unit tests for feature engineering."""

import pandas as pd
import numpy as np
import pytest
from src.features.engineer import assemble, split, LAUNCH_DATE


def _make_mrr(n: int = 24, start: str = "2024-05-01") -> pd.DataFrame:
    months = pd.date_range(start=start, periods=n, freq="MS")
    return pd.DataFrame({"month": months, "mrr": np.linspace(10_000, 70_000, n),
                         "plan_count": range(100, 100 + n),
                         "unique_customers": range(90, 90 + n)})


def _make_renewals(n: int = 24, start: str = "2024-05-01") -> pd.DataFrame:
    months = pd.date_range(start=start, periods=n, freq="MS")
    return pd.DataFrame({"month": months, "applied": [800] * n,
                         "cancelled": [150] * n, "total_renewals": [950] * n})


def _make_orders(n: int = 24, start: str = "2024-05-01") -> pd.DataFrame:
    months = pd.date_range(start=start, periods=n, freq="MS")
    return pd.DataFrame({"month": months, "new_orders": [1400] * n,
                         "cancelled_orders": [400] * n})


def _make_future(n: int = 3, start: str = "2026-04-01") -> pd.DataFrame:
    months = pd.date_range(start=start, periods=n, freq="MS")
    return pd.DataFrame({"month": months, "future_mrr_booked": [18_000_000] * n})


class TestAssemble:
    def test_drops_pre_launch_rows(self):
        mrr = _make_mrr(30, start="2024-01-01")
        df = assemble(mrr, _make_renewals(30, "2024-01-01"), _make_orders(30, "2024-01-01"), _make_future())
        assert df["month"].min() >= LAUNCH_DATE

    def test_lag_columns_created(self):
        df = assemble(_make_mrr(), _make_renewals(), _make_orders(), _make_future())
        assert "mrr_lag1" in df.columns
        assert "mrr_lag2" in df.columns
        assert "mrr_lag3" in df.columns

    def test_renewal_rate_computed(self):
        df = assemble(_make_mrr(), _make_renewals(), _make_orders(), _make_future())
        expected = 800 / (800 + 150)
        assert abs(df["renewal_rate"].dropna().iloc[0] - expected) < 1e-6

    def test_month_num_starts_at_zero(self):
        df = assemble(_make_mrr(), _make_renewals(), _make_orders(), _make_future())
        assert df["month_num"].iloc[0] == 0

    def test_no_duplicate_months(self):
        df = assemble(_make_mrr(), _make_renewals(), _make_orders(), _make_future())
        assert df["month"].nunique() == len(df)


class TestSplit:
    def test_no_overlap(self):
        df = assemble(_make_mrr(), _make_renewals(), _make_orders(), _make_future())
        train_end   = pd.Timestamp("2025-12-01")
        val_start   = pd.Timestamp("2026-01-01")
        current     = pd.Timestamp("2026-04-01")
        train, val = split(df, train_end, val_start, current)
        assert train["month"].max() <= train_end
        assert val["month"].min() >= val_start
        assert (current not in train["month"].values) and (current not in val["month"].values)

    def test_current_month_excluded(self):
        df = assemble(_make_mrr(), _make_renewals(), _make_orders(), _make_future())
        current = pd.Timestamp("2026-04-01")
        train, val = split(df, pd.Timestamp("2025-12-01"), pd.Timestamp("2026-01-01"), current)
        combined = pd.concat([train, val])
        assert current not in combined["month"].values
