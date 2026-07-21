"""Defensive rotation tactical strategy."""

import pandas as pd
import numpy as np

from strategies.base import Strategy
from factors.meta.regime import VolatilityRegimeFactor, TrendRegimeFactor


class DefensiveRotationStrategy(Strategy):
    """
    Defensive rotation tactical strategy.

    Rotates between offensive (growth/momentum) and defensive (value/low-vol) positions
    based on market regime detection.
    """

    def __init__(
        self,
        offensive_factors: list = None,
        defensive_factors: list = None,
        num_positions: int = 50,
        lookback: int = 63,
        vol_threshold: float = 0.20,
    ):
        self.offensive_factors = offensive_factors or ["momentum", "trend"]
        self.defensive_factors = defensive_factors or ["pe_ratio", "volatility_regime"]
        self.num_positions = num_positions
        self.lookback = lookback
        self.vol_threshold = vol_threshold
        self.vol_regime = VolatilityRegimeFactor(lookback=lookback)
        self.trend_regime = TrendRegimeFactor(lookback=lookback * 2)

    @property
    def name(self) -> str:
        return "defensive_rotation"

    @property
    def rebalancing_frequency(self) -> str:
        return "weekly"

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict,
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        """Generate defensive rotation weights."""
        if "close" in prices.columns:
            close = prices["close"].unstack(level="ticker")
        else:
            close = prices

        # Detect market regime
        market_returns = close.mean(axis=1).pct_change()
        market_vol = market_returns.iloc[-self.lookback:].std() * np.sqrt(252)

        # Determine regime
        if market_vol > self.vol_threshold:
            regime = "defensive"
        elif market_returns.iloc[-self.lookback:].mean() * 252 > 0.10:
            regime = "offensive"
        else:
            regime = "neutral"

        # Select factors based on regime
        if regime == "offensive":
            active_factors = self.offensive_factors
        elif regime == "defensive":
            active_factors = self.defensive_factors
        else:
            active_factors = self.offensive_factors + self.defensive_factors

        # Compute combined factor scores
        from factors.registry import FactorRegistry

        data = close.stack().to_frame("close").reset_index()
        data = data.rename(columns={"level_0": "date", "level_1": "ticker"})
        data = data.set_index(["date", "ticker"])

        combined_scores = pd.Series(0.0, index=close.columns)
        valid_factors = 0

        for factor_name in active_factors:
            try:
                factor = FactorRegistry.get_factor(factor_name)
                factor_values = factor.compute(data)

                if date in factor_values.index.get_level_values(0):
                    values = factor_values.loc[date].iloc[:, 0]
                else:
                    available_dates = factor_values.index.get_level_values(0).unique()
                    recent_date = available_dates[available_dates <= date][-1]
                    values = factor_values.loc[recent_date].iloc[:, 0]

                values = values.reindex(close.columns, fill_value=0)
                combined_scores += values.fillna(0)
                valid_factors += 1
            except Exception:
                continue

        if valid_factors > 0:
            combined_scores /= valid_factors

        # Rank and select top
        ranked = combined_scores.rank(ascending=False)
        n = len(ranked)
        n_long = min(self.num_positions, n)

        weights = pd.Series(0.0, index=ranked.index)
        weights[ranked <= n_long] = 1.0 / n_long

        return weights.reindex(close.columns, fill_value=0)
