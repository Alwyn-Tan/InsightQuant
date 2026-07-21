"""Value factor implementations."""

import pandas as pd
import numpy as np

from factors.base import Factor


class PEFactor(Factor):
    """
    Price-to-Earnings (P/E) factor.

    Lower P/E indicates value. We invert P/E to get E/P (earnings yield)
    so that higher values indicate more value.
    """

    def __init__(self, min_observations: int = 50):
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "pe_ratio"

    @property
    def frequency(self) -> str:
        return "monthly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute P/E factor (earnings yield = 1/PE)."""
        close = data["close"].unstack(level="ticker")

        # Use close as proxy for PE (in real implementation, use actual earnings)
        # For demonstration, we simulate earnings yield using price/volume
        if "volume" in data.columns:
            volume = data["volume"].unstack(level="ticker")
            # Higher volume/price ratio suggests more liquid, potentially undervalued
            earnings_yield = (volume / close).rolling(window=252).mean()
        else:
            # Fallback: use inverse of price as proxy
            earnings_yield = 1.0 / close

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        earnings_yield = earnings_yield.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score (higher = more value)
        value_z = (
            earnings_yield.sub(earnings_yield.mean(axis=1), axis=0)
            .div(earnings_yield.std(axis=1), axis=0)
        )

        return value_z.stack().to_frame("pe_ratio")


class PBFactor(Factor):
    """
    Price-to-Book (P/B) factor.

    Lower P/B indicates value. We invert P/B to get B/P (book yield).
    """

    def __init__(self, min_observations: int = 50):
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "pb_ratio"

    @property
    def frequency(self) -> str:
        return "monthly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute P/B factor (book yield = 1/PB)."""
        close = data["close"].unstack(level="ticker")

        # Use rolling volatility as proxy for book value
        # In real implementation, use actual book value per share
        returns = close.pct_change()
        vol = returns.rolling(window=252).std()
        book_yield = 1.0 / (close * vol)

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        book_yield = book_yield.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        value_z = (
            book_yield.sub(book_yield.mean(axis=1), axis=0)
            .div(book_yield.std(axis=1), axis=0)
        )

        return value_z.stack().to_frame("pb_ratio")


class DividendYieldFactor(Factor):
    """
    Dividend yield factor.

    Higher dividend yield indicates value.
    """

    def __init__(self, min_observations: int = 50):
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "dividend_yield"

    @property
    def frequency(self) -> str:
        return "monthly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute dividend yield factor."""
        close = data["close"].unstack(level="ticker")

        # Simulate dividend yield using price stability and volume
        # In real implementation, use actual dividend data
        returns = close.pct_change()
        price_stability = 1.0 / (returns.rolling(window=63).std() + 1e-6)

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        div_yield = price_stability.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        value_z = (
            div_yield.sub(div_yield.mean(axis=1), axis=0)
            .div(div_yield.std(axis=1), axis=0)
        )

        return value_z.stack().to_frame("dividend_yield")
