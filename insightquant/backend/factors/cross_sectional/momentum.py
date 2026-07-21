"""Cross-sectional momentum factor."""

import pandas as pd
import numpy as np

from factors.base import Factor


class MomentumFactor(Factor):
    """
    Cross-sectional momentum factor.

    Computes the return over a long lookback period excluding
    the most recent short period to avoid short-term reversal.

    Default: 12-month minus 1-month return (252 - 21 trading days).
    """

    def __init__(
        self,
        lookback_long: int = 252,
        lookback_short: int = 21,
        min_observations: int = 50,
    ):
        self.lookback_long = lookback_long
        self.lookback_short = lookback_short
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return f"momentum_{self.lookback_long}_{self.lookback_short}"

    @property
    def frequency(self) -> str:
        return "monthly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute momentum factor values."""
        close = data["close"].unstack(level="ticker")

        # Raw momentum
        momentum = (
            close.shift(self.lookback_short) - close.shift(self.lookback_long)
        ) / close.shift(self.lookback_long)

        # Require minimum observations
        valid_obs = close.notna().rolling(window=self.lookback_long).sum()
        momentum = momentum.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        momentum_z = (
            momentum.sub(momentum.mean(axis=1), axis=0)
            .div(momentum.std(axis=1), axis=0)
        )

        return momentum_z.stack().to_frame("momentum")
