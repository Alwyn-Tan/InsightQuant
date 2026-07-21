"""Yahoo Finance data loader."""

from typing import Optional
import pandas as pd
import numpy as np

from data.loaders.base import DataLoader


class YFinanceLoader(DataLoader):
    """
    Yahoo Finance data loader.

    Loads OHLCV data from Yahoo Finance using yfinance library.
    """

    def __init__(self, cache_dir: Optional[str] = None):
        self.cache_dir = cache_dir
        self._cache = {}

    def load_universe(self, universe: str, start: str, end: str) -> pd.DataFrame:
        """
        Load OHLCV data for a universe of tickers.

        Parameters
        ----------
        universe : str
            Universe name (e.g., "SPY" for S&P 500 constituents).
        start : str
            Start date (YYYY-MM-DD).
        end : str
            End date (YYYY-MM-DD).

        Returns
        -------
        pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.
        """
        try:
            import yfinance as yf
        except ImportError:
            raise ImportError("yfinance is required. Install with: pip install yfinance")

        # Get tickers for universe
        tickers = self._get_universe_tickers(universe)

        # Download data
        data = yf.download(
            tickers,
            start=start,
            end=end,
            progress=False,
            auto_adjust=True,
        )

        if data.empty:
            return pd.DataFrame()

        # Handle single ticker case
        if isinstance(tickers, str) or len(tickers) == 1:
            ticker = tickers[0] if isinstance(tickers, list) else tickers
            data.columns = pd.MultiIndex.from_product([data.columns, [ticker]])

        # Reshape to MultiIndex [date, ticker]
        data = data.stack(level=1).reset_index()
        data = data.rename(columns={"level_1": "ticker", "Date": "date"})
        data = data.set_index(["date", "ticker"])

        # Rename columns to lowercase
        data.columns = [c.lower().replace("adj close", "close") for c in data.columns]

        # Ensure required columns exist
        required = ["open", "high", "low", "close", "volume"]
        for col in required:
            if col not in data.columns:
                data[col] = np.nan

        return data[required]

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
        try:
            import yfinance as yf
        except ImportError:
            raise ImportError("yfinance is required. Install with: pip install yfinance")

        data = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)

        if data.empty:
            return pd.DataFrame()

        data.columns = [c.lower().replace("adj close", "close") for c in data.columns]
        data.index.name = "date"

        required = ["open", "high", "low", "close", "volume"]
        for col in required:
            if col not in data.columns:
                data[col] = np.nan

        return data[required]

    def _get_universe_tickers(self, universe: str) -> list:
        """Get tickers for a universe."""
        # Common universe mappings
        universes = {
            "SPY": [
                "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "BRK-B",
                "JPM", "JNJ", "V", "PG", "UNH", "HD", "MA", "BAC", "ABBV", "PFE",
                "KO", "PEP", "TMO", "COST", "DIS", "CSCO", "VZ", "ADBE", "CRM",
                "ACN", "WMT", "MRK", "NKE", "ABT", "CMCSA", "XOM", "TXN", "AVGO",
                "QCOM", "NEE", "BMY", "PM", "RTX", "HON", "UNP", "LIN", "AMGN",
                "LOW", "SPGI", "UPS", "MDT", "CVX", "IBM", "GS", "MS", "BLK",
            ],
            "QQQ": [
                "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "PEP",
                "COST", "AVGO", "CSCO", "TMUS", "ADBE", "NFLX", "CMCSA", "AMD",
                "INTC", "QCOM", "TXN", "HON", "AMGN", "SBUX", "INTU", "GILD",
                "MDLZ", "ISRG", "VRTX", "BKNG", "ADP", "FISV", "ATVI", "PYPL",
                "CSX", "MU", "LRCX", "KLAC", "SNPS", "CDNS", "FTNT", "ANSS",
                "DXCM", "ENPH", "PANW", "CRWD", "ZS", "OKTA", "DDOG", "NET",
                "PLTR", "RBLX", "SNOW", "ZM", "DOCU", "UBER", "LYFT", "ABNB",
            ],
            "DIA": [
                "AAPL", "MSFT", "V", "UNH", "JPM", "WMT", "JNJ", "PG", "HD",
                "KO", "DIS", "MRK", "CSCO", "NKE", "TRV", "AXP", "BA", "GS",
                "IBM", "MMM", "INTC", "CVX", "VZ", "CAT", "HON", "AMGN", "MCD",
                "WBA", "CRM", "DOW",
            ],
        }

        if universe.upper() in universes:
            return universes[universe.upper()]

        # If universe is a single ticker, return it
        return [universe]
