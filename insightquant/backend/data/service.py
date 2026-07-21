"""Data service for loading and managing market data."""

from typing import Optional
import pandas as pd

from data.loaders.yfinance_loader import YFinanceLoader
from data.cache import DataCache


class DataService:
    """
    Data service for loading market data with caching.

    Provides a unified interface for loading data from various sources
    with transparent caching.
    """

    def __init__(
        self,
        cache_dir: str = ".cache",
        default_source: str = "yfinance",
    ):
        self.cache = DataCache(cache_dir)
        self.default_source = default_source

        # Initialize loaders
        self._loaders = {
            "yfinance": YFinanceLoader(),
        }

    def load_universe(
        self,
        universe: str,
        start: str,
        end: str,
        source: Optional[str] = None,
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """
        Load OHLCV data for a universe.

        Parameters
        ----------
        universe : str
            Universe name.
        start : str
            Start date.
        end : str
            End date.
        source : str, optional
            Data source.
        use_cache : bool
            Whether to use cache.

        Returns
        -------
        pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.
        """
        source = source or self.default_source
        cache_key = f"{source}_{universe}_{start}_{end}"

        if use_cache:
            cached = self.cache.get(cache_key, max_age_days=1)
            if cached is not None:
                return cached

        loader = self._loaders.get(source)
        if loader is None:
            raise ValueError(f"Unknown data source: {source}")

        data = loader.load_universe(universe, start, end)

        if use_cache and not data.empty:
            self.cache.set(cache_key, data)

        return data

    def load_single(
        self,
        ticker: str,
        start: str,
        end: str,
        source: Optional[str] = None,
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """
        Load OHLCV data for a single ticker.

        Parameters
        ----------
        ticker : str
            Ticker symbol.
        start : str
            Start date.
        end : str
            End date.
        source : str, optional
            Data source.
        use_cache : bool
            Whether to use cache.

        Returns
        -------
        pd.DataFrame
            DataFrame with OHLCV columns.
        """
        source = source or self.default_source
        cache_key = f"{source}_{ticker}_{start}_{end}"

        if use_cache:
            cached = self.cache.get(cache_key, max_age_days=1)
            if cached is not None:
                return cached

        loader = self._loaders.get(source)
        if loader is None:
            raise ValueError(f"Unknown data source: {source}")

        data = loader.load_single(ticker, start, end)

        if use_cache and not data.empty:
            self.cache.set(cache_key, data)

        return data

    def get_price(
        self,
        ticker: str,
        date: str,
        field: str = "close",
        source: Optional[str] = None,
    ) -> Optional[float]:
        """Get a single price point."""
        data = self.load_single(ticker, date, date, source)
        if data.empty or field not in data.columns:
            return None
        return data[field].iloc[0]
