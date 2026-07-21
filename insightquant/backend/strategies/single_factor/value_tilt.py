"""Single-factor value tilt strategy."""

import pandas as pd
import numpy as np

from strategies.base import Strategy
from factors.cross_sectional.value import PEFactor


class ValueTiltStrategy(Strategy):
    """
    Single-factor value tilt strategy.

    Overweights assets with low P/E (high earnings yield), underweights expensive ones.
    """

    def __init__(
        self,
        num_positions: int = 50,
        long_pct: float = 0.5,
        neutralize: bool = True,
    ):
        self.num_positions = num_positions
        self.long_pct = long_pct
        self.neutralize = neutralize
        self.factor = PEFactor()

    @property
    def name(self) -> str:
        return "value_tilt"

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
        """Generate target weights based on value (low P/E)."""
        if "close" in prices.columns:
            close = prices["close"].unstack(level="ticker")
        else:
            close = prices

        # Compute value factor
        value = self.factor.compute(
            close.stack().to_frame("close")
            .reset_index()
            .set_index(["level_0", "level_1"])
            .rename(columns={"level_0": "date", "level_1": "ticker"})
        )

        # Get value values for current date
        if date in value.index.get_level_values(0):
            val_values = value.loc[date]["pe_ratio"]
        else:
            available_dates = value.index.get_level_values(0).unique()
            recent_date = available_dates[available_dates <= date][-1]
            val_values = value.loc[recent_date]["pe_ratio"]

        # Rank and select top (highest value = lowest P/E)
        ranked = val_values.rank(ascending=False)
        n = len(ranked)
        n_long = int(n * self.long_pct)

        weights = pd.Series(0.0, index=ranked.index)
        weights[ranked <= n_long] = 1.0 / n_long

        if self.neutralize:
            weights[ranked > n_long] = -1.0 / (n - n_long)

        return weights.reindex(close.columns, fill_value=0)
