"""LightGBM-based revenue forecaster (challenger model).

EDA result: MAPE 4.38% on Jan–Mar 2026 validation set (UNLMTD).
Uses lag features + renewal_rate_lag1 + new_orders_lag1 + month_num.
Walk-forward prediction for multi-step horizon.
"""

import pandas as pd
import numpy as np
import lightgbm as lgb
from src.models.base import BaseForecaster
from src.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_FEATURES = ["mrr_lag1", "mrr_lag2", "mrr_lag3", "renewal_rate_lag1", "new_orders_lag1", "month_num"]
_DEFAULT_LAUNCH = pd.Timestamp("2024-05-01")


class LGBMForecaster(BaseForecaster):

    def __init__(
        self,
        n_estimators: int = 200,
        learning_rate: float = 0.05,
        max_depth: int = 4,
        min_child_samples: int = 2,
        subsample: float = 0.8,
        random_state: int = 42,
        verbose: int = -1,
        features: list[str] | None = None,
        launch_date: pd.Timestamp = _DEFAULT_LAUNCH,
    ) -> None:
        self._model = lgb.LGBMRegressor(
            n_estimators=n_estimators,
            learning_rate=learning_rate,
            max_depth=max_depth,
            min_child_samples=min_child_samples,
            subsample=subsample,
            random_state=random_state,
            verbose=verbose,
        )
        self._features = list(features) if features is not None else list(DEFAULT_FEATURES)
        self._launch_date = pd.Timestamp(launch_date)
        self._train: pd.DataFrame | None = None

    @property
    def name(self) -> str:
        return "lgbm"

    def _month_num(self, ts: pd.Timestamp) -> int:
        return int((ts.year - self._launch_date.year) * 12 + ts.month - self._launch_date.month)

    def fit(self, train: pd.DataFrame) -> None:
        available = [f for f in self._features if f in train.columns]
        self._features = available
        train_clean = train.dropna(subset=available + ["mrr"])
        self._model.fit(train_clean[available], train_clean["mrr"])
        self._train = train.copy()
        logger.info("LightGBM fitted on %d months", len(train_clean))

    def predict(self, horizon_months: list[pd.Timestamp]) -> pd.DataFrame:
        if self._train is None:
            raise RuntimeError("Call fit() before predict().")

        # Features that are carried forward from last known training value
        carry_features = [f for f in self._features
                          if not f.startswith("mrr_lag") and f != "month_num"]

        history_cols = ["month", "mrr"] + [c for c in carry_features if c in self._train.columns]
        history = self._train[history_cols].copy()

        preds = []
        for target_month in horizon_months:
            last3 = history.tail(3)
            row: dict = {"month_num": self._month_num(target_month)}

            for lag in [1, 2, 3]:
                key = f"mrr_lag{lag}"
                if key in self._features:
                    row[key] = last3["mrr"].iloc[-lag] if len(last3) >= lag else np.nan

            for feat in carry_features:
                row[feat] = last3[feat].iloc[-1] if feat in last3.columns else np.nan

            X = pd.DataFrame([row])[self._features]
            pred = float(self._model.predict(X)[0])
            preds.append({"month": target_month, "predicted_mrr": pred,
                          "lower_bound": pred * 0.92, "upper_bound": pred * 1.08})

            new_row: dict = {"month": target_month, "mrr": pred}
            for feat in carry_features:
                new_row[feat] = row[feat]
            history = pd.concat([history, pd.DataFrame([new_row])], ignore_index=True)

        logger.info("LightGBM predicted %d months (walk-forward)", len(preds))
        return pd.DataFrame(preds)
