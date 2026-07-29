"""Equal-weight baseline for the fixed v0.1 ETF universe."""

from __future__ import annotations

import pandas as pd

from strategies.base import Strategy


class EqualWeightBaselineStrategy(Strategy):
    """Hold every eligible ETF at the same long-only target weight."""

    @property
    def name(self) -> str:
        """Return the stable persisted strategy key."""

        return "equal_weight_baseline"

    @property
    def rebalancing_frequency(self) -> str:
        """Rebalance after each completed calendar month."""

        return "monthly"

    @property
    def max_position_size(self) -> float:
        """Match the ten-instrument static ETF universe allocation."""

        return 0.10

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        """Equal-weight the eligibility output from the completed decision bar."""

        eligibility = factor_exposures.get("equal_weight_eligibility")
        if eligibility is None:
            raise ValueError("equal_weight_baseline requires an eligibility factor output")

        eligible = eligibility.reindex(current_weights.index).loc[lambda values: values > 0].index
        weights = pd.Series(0.0, index=current_weights.index)
        if not eligible.empty:
            weights.loc[eligible] = 1.0 / len(eligible)
        return weights

    def generate_factor_outputs(
        self,
        date: pd.Timestamp,
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> dict[str, pd.Series]:
        """Mark every instrument with a completed close as eligible."""

        close = prices["close"].unstack(level="ticker") if "close" in prices.columns else prices
        eligible = close.iloc[-1].reindex(current_weights.index).dropna().index
        values = pd.Series(0.0, index=current_weights.index)
        values.loc[eligible] = 1.0
        return {"equal_weight_eligibility": values}
