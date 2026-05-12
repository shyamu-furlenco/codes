"""Unit tests for forecasting models."""

import pandas as pd
import numpy as np
import pytest
from src.models.prophet_model import ProphetForecaster
from src.models.lgbm_model import LGBMForecaster
from src.models.evaluator import mape, evaluate, compare


def _make_train(n: int = 20) -> pd.DataFrame:
    months = pd.date_range("2024-05-01", periods=n, freq="MS")
    mrr = np.linspace(15_000_000, 70_000_000, n)
    df = pd.DataFrame({
        "month":              months,
        "mrr":                mrr,
        "mrr_lag1":           np.concatenate([[np.nan], mrr[:-1]]),
        "mrr_lag2":           np.concatenate([[np.nan, np.nan], mrr[:-2]]),
        "mrr_lag3":           np.concatenate([[np.nan, np.nan, np.nan], mrr[:-3]]),
        "renewal_rate_lag1":  [0.84] * n,
        "new_orders_lag1":    [1400.0] * n,
        "month_num":          list(range(n)),
    })
    return df


def _horizon(n: int = 3) -> list[pd.Timestamp]:
    return pd.date_range("2026-01-01", periods=n, freq="MS").tolist()


class TestProphetForecaster:
    def test_predict_returns_correct_shape(self):
        m = ProphetForecaster()
        m.fit(_make_train())
        preds = m.predict(_horizon(3))
        assert len(preds) == 3
        assert set(["month", "predicted_mrr", "lower_bound", "upper_bound"]).issubset(preds.columns)

    def test_predict_raises_before_fit(self):
        m = ProphetForecaster()
        with pytest.raises(RuntimeError):
            m.predict(_horizon())

    def test_predictions_positive(self):
        m = ProphetForecaster()
        m.fit(_make_train())
        preds = m.predict(_horizon())
        assert (preds["predicted_mrr"] > 0).all()

    def test_name(self):
        assert ProphetForecaster().name == "prophet"


class TestLGBMForecaster:
    def test_predict_returns_correct_shape(self):
        m = LGBMForecaster()
        m.fit(_make_train())
        preds = m.predict(_horizon(3))
        assert len(preds) == 3
        assert "predicted_mrr" in preds.columns

    def test_predict_raises_before_fit(self):
        m = LGBMForecaster()
        with pytest.raises(RuntimeError):
            m.predict(_horizon())

    def test_name(self):
        assert LGBMForecaster().name == "lgbm"


class TestEvaluator:
    def test_mape_perfect_forecast(self):
        s = pd.Series([100.0, 200.0, 300.0])
        assert mape(s, s) == pytest.approx(0.0)

    def test_mape_known_value(self):
        actual    = pd.Series([100.0, 200.0])
        predicted = pd.Series([110.0, 220.0])
        assert mape(actual, predicted) == pytest.approx(10.0)

    def test_evaluate_structure(self):
        actual = pd.DataFrame({"month": _horizon(), "mrr": [68e6, 70e6, 70e6]})
        preds  = pd.DataFrame({"month": _horizon(), "predicted_mrr": [67e6, 69e6, 71e6]})
        result = evaluate("test_model", actual, preds)
        assert "mape" in result
        assert "passes" in result
        assert result["n_months"] == 3

    def test_compare_sorts_by_mape(self):
        r1 = {"model": "A", "mape": 5.0, "mae": 1000, "passes": True,  "n_months": 3, "per_month": []}
        r2 = {"model": "B", "mape": 2.0, "mae": 500,  "passes": True,  "n_months": 3, "per_month": []}
        df = compare([r1, r2])
        assert df.iloc[0]["model"] == "B"
