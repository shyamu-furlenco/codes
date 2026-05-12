"""Abstract base class for revenue forecasting models."""

from abc import ABC, abstractmethod
import pandas as pd


class BaseForecaster(ABC):
    """All forecasters implement fit / predict / name."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def fit(self, train: pd.DataFrame) -> None:
        """Train on a DataFrame with columns [month, mrr, ...features]."""
        ...

    @abstractmethod
    def predict(self, horizon_months: list[pd.Timestamp]) -> pd.DataFrame:
        """Return DataFrame with columns [month, predicted_mrr, lower_bound, upper_bound]."""
        ...
