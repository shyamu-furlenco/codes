"""Prophet-based revenue forecaster."""

import pandas as pd
from prophet import Prophet
from src.models.base import BaseForecaster
from src.utils.logging import get_logger

logger = get_logger(__name__)


class ProphetForecaster(BaseForecaster):
    """Wraps Facebook Prophet for monthly MRR forecasting.

    EDA result: MAPE 2.28% on Jan–Mar 2026 validation set.
    Recommended as primary model for UNLMTD vertical.
    """

    def __init__(
        self,
        changepoint_prior_scale: float = 0.3,
        yearly_seasonality: bool = False,
        weekly_seasonality: bool = False,
        daily_seasonality: bool = False,
        growth: str = "linear",
    ) -> None:
        self._params = dict(
            changepoint_prior_scale=changepoint_prior_scale,
            yearly_seasonality=yearly_seasonality,
            weekly_seasonality=weekly_seasonality,
            daily_seasonality=daily_seasonality,
            growth=growth,
        )
        self._model: Prophet | None = None
        self._train_end: pd.Timestamp | None = None

    @property
    def name(self) -> str:
        return "prophet"

    def fit(self, train: pd.DataFrame) -> None:
        prophet_df = train[["month", "mrr"]].rename(columns={"month": "ds", "mrr": "y"})
        self._model = Prophet(**self._params)
        self._model.fit(prophet_df)
        self._train_end = train["month"].max()
        logger.info("Prophet fitted on %d months (up to %s)", len(train), self._train_end.date())

    def predict(self, horizon_months: list[pd.Timestamp]) -> pd.DataFrame:
        if self._model is None:
            raise RuntimeError("Call fit() before predict().")

        n_periods = len(horizon_months)
        future = self._model.make_future_dataframe(periods=n_periods, freq="MS")
        forecast = self._model.predict(future)

        result = (
            forecast[forecast["ds"].isin(horizon_months)][["ds", "yhat", "yhat_lower", "yhat_upper"]]
            .rename(columns={"ds": "month", "yhat": "predicted_mrr",
                             "yhat_lower": "lower_bound", "yhat_upper": "upper_bound"})
            .reset_index(drop=True)
        )
        logger.info("Prophet predicted %d months", len(result))
        return result
