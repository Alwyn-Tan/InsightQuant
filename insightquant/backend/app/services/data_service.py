"""Data service layer."""

from typing import List, Optional
import pandas as pd

from data.service import DataService as DataServiceBackend


class DataService:
    """Service for data loading and caching."""

    def __init__(self):
        self._backend = DataServiceBackend()

    def load_universe(self, universe_name: str) -> List[str]:
        """Load universe constituents."""
        # Get tickers from the data service backend
        from data.loaders.yfinance_loader import YFinanceLoader
        loader = YFinanceLoader()
        tickers = loader._get_universe_tickers(universe_name)
        return tickers

    def load_prices(self, tickers: List[str], start: str, end: str) -> pd.DataFrame:
        """Load price data for given tickers."""
        return self._backend.load_universe(
            universe=tickers[0] if len(tickers) == 1 else tickers[0],
            start=start,
            end=end,
        )

    def get_price(self, ticker: str, date: str, field: str = "close") -> Optional[float]:
        """Get a single price point."""
        return self._backend.get_price(ticker, date, field)
