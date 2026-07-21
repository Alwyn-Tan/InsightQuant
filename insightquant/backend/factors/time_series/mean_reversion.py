"""Mean reversion factor implementations."""

import pandas as pd
import numpy as np

from factors.base import Factor


class MeanReversionFactor(Factor):
    """
    Short-term mean reversion factor.

    Assets that have recently underperformed tend to revert.
    Negative of recent returns indicates mean reversion potential.
    """

    def __init__(self, lookback: int = 5, min_observations: int = 3):
        self.lookback = lookback
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return f"mean_reversion_{self.lookback}"

    @property
    def frequency(self) -> str:
        return "daily"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute mean reversion factor."""
        close = data["close"].unstack(level="ticker")

        # Recent returns (negative = mean reversion signal)
        recent_returns = close.pct_change(self.lookback)

        # Invert: negative recent returns -> positive factor value
        mean_rev = -recent_returns

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        mean_rev = mean_rev.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        mean_rev_z = (
            mean_rev.sub(mean_rev.mean(axis=1), axis=0)
            .div(mean_rev.std(axis=1), axis=0)
        )

        return mean_rev_z.stack().to_frame(f"mean_reversion_{self.lookback}")


class RSIReversionFactor(Factor):
    """
    RSI-based mean reversion factor.

    Extreme RSI values (high or low) indicate overbought/oversold conditions.
    """

    def __init__(self, lookback: int = 14, min_observations: int = 10):
        self.lookback = lookback
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return f"rsi_reversion_{self.lookback}"

    @property
    def frequency(self) -> str:
        return "daily"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute RSI-based mean reversion factor."""
        close = data["close"].unstack(level="ticker")

        # Calculate RSI
        delta = close.diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)

        avg_gain = gain.rolling(window=self.lookback).mean()
        avg_loss = loss.rolling(window=self.lookback).mean()

        rs = avg_gain / (avg_loss + 1e-6)
        rsi = 100 - (100 / (1 + rs))

        # RSI reversion: extreme values revert to 50
        rsi_reversion = -(rsi - 50) / 50  # Normalize to [-1, 1]

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        rsi_reversion = rsi_reversion.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        rsi_z = (
            rsi_reversion.sub(rsi_reversion.mean(axis=1), axis=0)
            .div(rsi_reversion.std(axis=1), axis=0)
        )

        return rsi_z.stack().to_frame(f"rsi_reversion_{self.lookback}")


class BollingerReversionFactor(Factor):
    """
    Bollinger Bands mean reversion factor.

    Measures how far price is from the moving average relative to volatility.
    """

    def __init__(self, lookback: int = 20, num_std: int = 2, min_observations: int = 15):
        self.lookback = lookback
        self.num_std = num_std
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return f"bollinger_reversion_{self.lookback}"

    @property
    def frequency(self) -> str:
        return "daily"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute Bollinger Bands mean reversion factor."""
        close = data["close"].unstack(level="ticker")

        # Calculate Bollinger Bands
        ma = close.rolling(window=self.lookback).mean()
        std = close.rolling(window=self.lookback).std()
        upper = ma + self.num_std * std
        lower = ma - self.num_std * std

        # Position within bands (-1 = lower, 0 = middle, 1 = upper)
        position = (close - ma) / (upper - lower + 1e-6)

        # Reversion signal: extreme positions revert
        reversion = -position

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        reversion = reversion.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        reversion_z = (
            reversion.sub(reversion.mean(axis=1), axis=0)
            .div(reversion.std(axis=1), axis=0)
        )

        return reversion_z.stack().to_frame(f"bollinger_reversion_{self.lookback}")
