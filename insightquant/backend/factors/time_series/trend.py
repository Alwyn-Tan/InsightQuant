"""Trend factor implementations."""

import pandas as pd
import numpy as np

from factors.base import Factor


class TrendFactor(Factor):
    """
    Time-series trend factor.

    Measures the strength and direction of price trends.
    Uses linear regression slope over a lookback period.
    """

    def __init__(self, lookback: int = 63, min_observations: int = 30):
        self.lookback = lookback
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return f"trend_{self.lookback}"

    @property
    def frequency(self) -> str:
        return "weekly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute trend factor using linear regression slope."""
        close = data["close"].unstack(level="ticker")

        # Calculate rolling linear regression slope
        def _slope(series):
            if series.isna().sum() > len(series) * 0.2:  # Allow up to 20% missing
                return np.nan
            x = np.arange(len(series))
            y = series.values
            mask = ~np.isnan(y)
            if mask.sum() < self.min_observations:
                return np.nan
            slope, _ = np.polyfit(x[mask], y[mask], 1)
            return slope

        # Rolling slope
        trend = close.rolling(window=self.lookback).apply(_slope, raw=False)

        # Normalize by price level
        trend_normalized = trend / close

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        trend_normalized = trend_normalized.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        trend_z = (
            trend_normalized.sub(trend_normalized.mean(axis=1), axis=0)
            .div(trend_normalized.std(axis=1), axis=0)
        )

        return trend_z.stack().to_frame(f"trend_{self.lookback}")


class MovingAverageCrossoverFactor(Factor):
    """
    Moving average crossover trend factor.

    Positive when short MA > long MA (uptrend), negative otherwise.
    """

    def __init__(self, short_window: int = 20, long_window: int = 50):
        self.short_window = short_window
        self.long_window = long_window

    @property
    def name(self) -> str:
        return f"ma_crossover_{self.short_window}_{self.long_window}"

    @property
    def frequency(self) -> str:
        return "weekly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute MA crossover factor."""
        close = data["close"].unstack(level="ticker")

        # Calculate moving averages
        ma_short = close.rolling(window=self.short_window).mean()
        ma_long = close.rolling(window=self.long_window).mean()

        # Crossover signal normalized by price
        crossover = (ma_short - ma_long) / close

        # Cross-sectional z-score
        crossover_z = (
            crossover.sub(crossover.mean(axis=1), axis=0)
            .div(crossover.std(axis=1), axis=0)
        )

        return crossover_z.stack().to_frame(f"ma_crossover_{self.short_window}_{self.long_window}")
