"""Base factor class."""

from abc import ABC, abstractmethod

import pandas as pd


class Factor(ABC):
    """Abstract base class for all factors."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable factor name."""
        pass

    @property
    @abstractmethod
    def frequency(self) -> str:
        """Computation frequency: daily, weekly, monthly, quarterly."""
        pass

    @abstractmethod
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Compute factor values from market data.

        Parameters
        ----------
        data : pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.

        Returns
        -------
        pd.DataFrame
            DataFrame indexed [date, ticker] with factor values.
            Values should be standardized (z-scores preferred).
        """
        pass
