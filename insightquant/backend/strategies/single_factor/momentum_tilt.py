"""Single-factor momentum tilt strategy."""

import pandas as pd
import numpy as np

from strategies.base import Strategy
from factors.cross_sectional.momentum import MomentumFactor


class MomentumTiltStrategy(Strategy):
    """
    Single-factor momentum tilt strategy.

    Overweights assets with high momentum, underweights those with low momentum.
    """

    def __init__(
        self,
        lookback_long: int = 252,
        lookback_short: int = 21,
        num_positions: int = 50,
        long_pct: float = 0.5,
        neutralize: bool = True,
    ):
        self._lookback_long = lookback_long
        self._lookback_short = lookback_short
        self.num_positions = num_positions
        self.long_pct = long_pct
        self.neutralize = neutralize
        self.factor = MomentumFactor(
            lookback_long=lookback_long,
            lookback_short=lookback_short,
        )

    @property
    def name(self) -> str:
        return f"momentum_tilt_{self._lookback_long}_{self._lookback_short}"

    @property
    def rebalancing_frequency(self) -> str:
        return "monthly"

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict,
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        """Generate target weights based on momentum."""
        # Compute momentum factor
        if "close" in prices.columns:
            close = prices["close"].unstack(level="ticker")
        else:
            close = prices

        # Compute momentum
        momentum = self.factor.compute(
            close.stack().to_frame("close")
            .reset_index()
            .set_index(["level_0", "level_1"])
            .rename(columns={"level_0": "date", "level_1": "ticker"})
        )

        # Get momentum values for current date
        if date in momentum.index.get_level_values(0):
            mom_values = momentum.loc[date]["momentum"]
        else:
            # Use most recent available
            available_dates = momentum.index.get_level_values(0).unique()
            recent_date = available_dates[available_dates <= date][-1]
            mom_values = momentum.loc[recent_date]["momentum"]

        # Rank and select top/bottom
        ranked = mom_values.rank(ascending=False)
        n = len(ranked)
        n_long = int(n * self.long_pct)

        weights = pd.Series(0.0, index=ranked.index)
        weights[ranked <= n_long] = 1.0 / n_long

        # If neutralizing, short bottom half
        if self.neutralize:
            weights[ranked > n_long] = -1.0 / (n - n_long)

        return weights.reindex(close.columns, fill_value=0)
