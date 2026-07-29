"""Trend-filtered monthly momentum rotation for the v0.1 ETF universe."""

from __future__ import annotations

import pandas as pd

from strategies.single_factor.momentum_rotation import MomentumRotationStrategy


class TrendFilteredMomentumRotationStrategy(MomentumRotationStrategy):
    """Equal-weight top momentum ETFs that close above their trend average."""

    def __init__(
        self,
        lookback_long: int = 252,
        lookback_short: int = 21,
        trend_lookback: int = 200,
        num_positions: int = 5,
    ) -> None:
        super().__init__(
            lookback_long=lookback_long,
            lookback_short=lookback_short,
            num_positions=num_positions,
        )
        if trend_lookback <= 0:
            raise ValueError("trend_lookback must be greater than zero")
        self.trend_lookback = trend_lookback

    @property
    def name(self) -> str:
        """Return the stable persisted strategy key."""

        return "trend_filtered_momentum_rotation"

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        """Select top momentum ETFs only while their completed trend is positive."""

        momentum = factor_exposures.get("momentum")
        trend = factor_exposures.get("trend")
        if momentum is None or trend is None:
            raise ValueError("trend-filtered momentum requires momentum and trend outputs")

        universe = current_weights.index
        eligible = momentum.reindex(universe).where(trend.reindex(universe) > 0).dropna().sort_values(ascending=False)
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
        """Calculate momentum and the completed moving-average trend filter."""

        close = prices["close"].unstack(level="ticker") if "close" in prices.columns else prices
        universe = current_weights.index
        required_history = max(self.lookback_long, self.trend_lookback)
        if len(close) <= required_history:
            empty = pd.Series(float("nan"), index=universe)
            return {"momentum": empty, "trend": empty.copy()}

        long_reference = close.iloc[-(self.lookback_long + 1)]
        short_reference = close.iloc[-(self.lookback_short + 1)]
        momentum = (short_reference / long_reference) - 1.0
        trend_average = close.iloc[-self.trend_lookback :].mean()
        trend = (close.iloc[-1] > trend_average).astype(float)
        return {
            "momentum": momentum.reindex(universe),
            "trend": trend.reindex(universe),
        }
