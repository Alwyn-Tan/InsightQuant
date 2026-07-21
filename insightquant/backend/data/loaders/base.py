"""Base data loader class."""

from abc import ABC, abstractmethod
from typing import Optional

import pandas as pd


class DataLoader(ABC):
    """Abstract base class for data loaders."""

    @abstractmethod
    def load_universe(self, universe: str, start: str, end: str) -> pd.DataFrame:
        """
        Load OHLCV data for a universe of tickers.

        Parameters
        ----------
        universe : str
            Universe name (e.g., "SPY", "QQQ").
        start : str
            Start date (YYYY-MM-DD).
        end : str
            End date (YYYY-MM-DD).

        Returns
        -------
        pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.
        """
        pass

    @abstractmethod
    def load_single(self, ticker: str, start: str, end: str) -> pd.DataFrame:
        """
        Load OHLCV data for a single ticker.

        Parameters
        ----------
        ticker : str
            Ticker symbol.
        start : str
            Start date (YYYY-MM-DD).
        end : str
            End date (YYYY-MM-DD).

        Returns
        -------
        pd.DataFrame
            DataFrame with OHLCV columns.
        """
        pass
