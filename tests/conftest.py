"""Test fixtures and configuration."""

import pytest
import pandas as pd
import numpy as np


@pytest.fixture
def sample_ohlcv_data():
    """Generate sample OHLCV data for testing."""
    dates = pd.date_range(start="2020-01-01", end="2023-12-31", freq="B")
    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]

    data = []
    for ticker in tickers:
        np.random.seed(hash(ticker) % (2**32))
        returns = np.random.normal(0.0005, 0.02, len(dates))
        prices = 100 * (1 + returns).cumprod()

        df = pd.DataFrame({
            "open": prices * (1 + np.random.normal(0, 0.001, len(dates))),
            "high": prices * (1 + np.random.normal(0.01, 0.001, len(dates))),
            "low": prices * (1 - np.random.normal(0.01, 0.001, len(dates))),
            "close": prices,
            "volume": np.random.randint(1_000_000, 10_000_000, len(dates)),
        }, index=dates)
        df["ticker"] = ticker
        data.append(df)

    combined = pd.concat(data)
    combined = combined.reset_index().rename(columns={"index": "date"})
    combined = combined.set_index(["date", "ticker"])

    return combined


@pytest.fixture
def sample_prices():
    """Generate sample price data."""
    dates = pd.date_range(start="2020-01-01", end="2023-12-31", freq="B")
    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]

    prices = pd.DataFrame(index=dates, columns=tickers)
    for ticker in tickers:
        np.random.seed(hash(ticker) % (2**32))
        returns = np.random.normal(0.0005, 0.02, len(dates))
        prices[ticker] = 100 * (1 + returns).cumprod()

    return prices
