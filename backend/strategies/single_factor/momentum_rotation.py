"""Long-only monthly momentum rotation for the static v0.1 ETF universe."""

from __future__ import annotations

import pandas as pd

from strategies.base import Strategy


class MomentumRotationStrategy(Strategy):
    """Equal-weight the strongest ETFs by 12-month-minus-1-month momentum."""

    def __init__(
        self,
        lookback_long: int = 252,
        lookback_short: int = 21,
        num_positions: int = 5,
    ) -> None:
        if lookback_short <= 0 or lookback_long <= lookback_short:
            raise ValueError("lookback_long must be greater than lookback_short and both positive")
        if num_positions <= 0:
            raise ValueError("num_positions must be greater than zero")
        self.lookback_long = lookback_long
        self.lookback_short = lookback_short
        self.num_positions = num_positions

    @property
    def name(self) -> str:
        """Return the stable persisted strategy key."""

        return "momentum_rotation"

    @property
    def rebalancing_frequency(self) -> str:
        """Rebalance only after each completed calendar month."""

        return "monthly"

    @property
    def max_position_size(self) -> float:
        """Match the equal allocation across the configured selected positions."""

        return 1.0 / self.num_positions

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        """Create a long-only target from the persisted decision-time momentum."""

        momentum = factor_exposures.get("momentum")
        if momentum is None:
            raise ValueError("momentum_rotation requires a momentum factor output")

        universe = current_weights.index
        eligible = momentum.reindex(universe).dropna().sort_values(ascending=False)
        selected = eligible.head(min(self.num_positions, len(eligible))).index
        if selected.empty:
            return pd.Series(0.0, index=universe)

        weights = pd.Series(0.0, index=universe)
        weights.loc[selected] = 1.0 / len(selected)
        return weights

    def generate_factor_outputs(
        self,
        date: pd.Timestamp,
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> dict[str, pd.Series]:
        """Calculate completed 12-month-minus-1-month momentum for each ETF."""

        close = prices["close"].unstack(level="ticker") if "close" in prices.columns else prices
        universe = current_weights.index
        if len(close) <= self.lookback_long:
            return {"momentum": pd.Series(float("nan"), index=universe)}

        long_reference = close.iloc[-(self.lookback_long + 1)]
        short_reference = close.iloc[-(self.lookback_short + 1)]
        momentum = (short_reference / long_reference) - 1.0
        return {"momentum": momentum.reindex(universe)}
