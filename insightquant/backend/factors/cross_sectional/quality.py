"""Quality factor implementations."""

import pandas as pd
import numpy as np

from factors.base import Factor


class ROEFactor(Factor):
    """
    Return on Equity (ROE) quality factor.

    Measures profitability - higher ROE indicates higher quality.
    """

    def __init__(self, min_observations: int = 50):
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "roe"

    @property
    def frequency(self) -> str:
        return "quarterly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute ROE factor."""
        close = data["close"].unstack(level="ticker")

        # Simulate ROE using price momentum and stability
        # In real implementation, use actual earnings and equity data
        returns = close.pct_change()

        # Consistent profitability = positive returns with low volatility
        avg_return = returns.rolling(window=252).mean()
        vol = returns.rolling(window=252).std()
        roe_proxy = avg_return / (vol + 1e-6)

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        roe_proxy = roe_proxy.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        quality_z = (
            roe_proxy.sub(roe_proxy.mean(axis=1), axis=0)
            .div(roe_proxy.std(axis=1), axis=0)
        )

        return quality_z.stack().to_frame("roe")


class DebtToEquityFactor(Factor):
    """
    Debt-to-Equity factor (inverse - lower is better quality).

    Lower debt-to-equity indicates higher financial quality.
    """

    def __init__(self, min_observations: int = 50):
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "debt_to_equity"

    @property
    def frequency(self) -> str:
        return "quarterly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute debt-to-equity factor (inverse)."""
        close = data["close"].unstack(level="ticker")

        # Simulate low leverage using price stability
        # In real implementation, use actual debt/equity ratios
        returns = close.pct_change()
        vol = returns.rolling(window=252).std()

        # Lower volatility suggests lower leverage
        inverse_de = 1.0 / (vol + 1e-6)

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        inverse_de = inverse_de.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        quality_z = (
            inverse_de.sub(inverse_de.mean(axis=1), axis=0)
            .div(inverse_de.std(axis=1), axis=0)
        )

        return quality_z.stack().to_frame("debt_to_equity")


class EarningsStabilityFactor(Factor):
    """
    Earnings stability quality factor.

    Measures consistency of earnings - higher stability is better.
    """

    def __init__(self, min_observations: int = 50):
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "earnings_stability"

    @property
    def frequency(self) -> str:
        return "quarterly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute earnings stability factor."""
        close = data["close"].unstack(level="ticker")

        # Use return consistency as proxy for earnings stability
        returns = close.pct_change()

        # Consistency = high mean / low std of returns
        rolling_mean = returns.rolling(window=252).mean()
        rolling_std = returns.rolling(window=252).std()
        stability = rolling_mean / (rolling_std + 1e-6)

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        stability = stability.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        quality_z = (
            stability.sub(stability.mean(axis=1), axis=0)
            .div(stability.std(axis=1), axis=0)
        )

        return quality_z.stack().to_frame("earnings_stability")
