"""Equal weight multi-factor strategy."""

import pandas as pd
import numpy as np

from strategies.base import Strategy
from factors.registry import FactorRegistry


class EqualWeightStrategy(Strategy):
    """
    Equal weight multi-factor strategy.

    Combines multiple factors with equal weights and selects top assets.
    """

    def __init__(
        self,
        factor_names: list = None,
        num_positions: int = 50,
        long_pct: float = 0.5,
        neutralize: bool = True,
    ):
        self.factor_names = factor_names or ["momentum", "pe_ratio", "roe"]
        self.num_positions = num_positions
        self.long_pct = long_pct
        self.neutralize = neutralize

    @property
    def name(self) -> str:
        return f"equal_weight_{'_'.join(self.factor_names)}"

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
        """Generate target weights combining multiple factors equally."""
        if "close" in prices.columns:
            close = prices["close"].unstack(level="ticker")
        else:
            close = prices

        # Prepare data for factor computation
        data = close.stack().to_frame("close").reset_index()
        data = data.rename(columns={"level_0": "date", "level_1": "ticker"})
        data = data.set_index(["date", "ticker"])

        # Compute each factor and average
        combined_scores = pd.Series(0.0, index=close.columns)
        valid_factors = 0

        for factor_name in self.factor_names:
            try:
                factor = FactorRegistry.get_factor(factor_name)
                factor_values = factor.compute(data)

                # Get values for current date
                if date in factor_values.index.get_level_values(0):
                    values = factor_values.loc[date].iloc[:, 0]
                else:
                    available_dates = factor_values.index.get_level_values(0).unique()
                    recent_date = available_dates[available_dates <= date][-1]
                    values = factor_values.loc[recent_date].iloc[:, 0]

                # Align indices
                values = values.reindex(close.columns, fill_value=0)
                combined_scores += values.fillna(0)
                valid_factors += 1
            except Exception:
                continue

        if valid_factors > 0:
            combined_scores /= valid_factors

        # Rank and select
        ranked = combined_scores.rank(ascending=False)
        n = len(ranked)
        n_long = int(n * self.long_pct)

        weights = pd.Series(0.0, index=ranked.index)
        weights[ranked <= n_long] = 1.0 / n_long

        if self.neutralize:
            weights[ranked > n_long] = -1.0 / (n - n_long)

        return weights.reindex(close.columns, fill_value=0)
