"""Regime detection factor implementations."""

import pandas as pd
import numpy as np
from sklearn.mixture import GaussianMixture

from factors.base import Factor


class VolatilityRegimeFactor(Factor):
    """
    Volatility regime detection factor.

    Identifies high/low volatility regimes and adjusts signals accordingly.
    In high volatility regimes, defensive positioning is favored.
    """

    def __init__(self, lookback: int = 63, min_observations: int = 30):
        self.lookback = lookback
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "volatility_regime"

    @property
    def frequency(self) -> str:
        return "weekly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute volatility regime factor."""
        close = data["close"].unstack(level="ticker")

        # Calculate rolling volatility
        returns = close.pct_change()
        vol = returns.rolling(window=self.lookback).std() * np.sqrt(252)

        # Volatility regime: high vol = defensive (lower factor value)
        # We use inverse volatility as the factor
        vol_regime = 1.0 / (vol + 1e-6)

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        vol_regime = vol_regime.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        regime_z = (
            vol_regime.sub(vol_regime.mean(axis=1), axis=0)
            .div(vol_regime.std(axis=1), axis=0)
        )

        return regime_z.stack().to_frame("volatility_regime")


class TrendRegimeFactor(Factor):
    """
    Trend regime detection factor.

    Identifies trending vs. mean-reverting regimes.
    In trending regimes, momentum strategies work better.
    In mean-reverting regimes, contrarian strategies work better.
    """

    def __init__(self, lookback: int = 126, min_observations: int = 60):
        self.lookback = lookback
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "trend_regime"

    @property
    def frequency(self) -> str:
        return "monthly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute trend regime factor."""
        close = data["close"].unstack(level="ticker")

        # Calculate Hurst exponent proxy
        # Trending: Hurst > 0.5, Mean-reverting: Hurst < 0.5
        returns = close.pct_change().dropna()

        def _hurst_exponent(prices):
            if len(prices) < self.min_observations:
                return np.nan
            lags = range(2, min(100, len(prices) // 4))
            tau = [np.std(np.subtract(prices[lag:], prices[:-lag])) for lag in lags]
            if len(tau) < 2:
                return np.nan
            reg = np.polyfit(np.log(list(lags)), np.log(tau), 1)
            return reg[0] * 2.0

        # Apply Hurst exponent calculation
        hurst = close.rolling(window=self.lookback).apply(
            lambda x: _hurst_exponent(x.values), raw=False
        )

        # Trend regime: higher Hurst = more trending
        # Normalize to z-score
        hurst_z = (
            hurst.sub(hurst.mean(axis=1), axis=0)
            .div(hurst.std(axis=1), axis=0)
        )

        return hurst_z.stack().to_frame("trend_regime")


class MacroRegimeFactor(Factor):
    """
    Macro regime detection factor.

    Uses market-level indicators to detect economic regimes
    (expansion, contraction, etc.) and adjusts factor exposures.
    """

    def __init__(self, lookback: int = 252, min_observations: int = 100):
        self.lookback = lookback
        self.min_observations = min_observations

    @property
    def name(self) -> str:
        return "macro_regime"

    @property
    def frequency(self) -> str:
        return "monthly"

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute macro regime factor."""
        close = data["close"].unstack(level="ticker")

        # Use market momentum as proxy for macro regime
        # Positive momentum = expansion (favor growth)
        # Negative momentum = contraction (favor value/defensive)
        returns = close.pct_change()

        # Market-level momentum (average across all assets)
        market_momentum = returns.mean(axis=1)

        # Expand to match close dimensions
        market_momentum_expanded = pd.DataFrame(
            np.tile(market_momentum.values[:, None], (1, close.shape[1])),
            index=close.index,
            columns=close.columns
        )

        # Macro regime factor
        macro_regime = market_momentum_expanded.rolling(window=self.lookback).mean()

        # Require minimum observations
        valid_obs = close.notna().sum(axis=1)
        macro_regime = macro_regime.where(valid_obs >= self.min_observations)

        # Cross-sectional z-score
        regime_z = (
            macro_regime.sub(macro_regime.mean(axis=1), axis=0)
            .div(macro_regime.std(axis=1), axis=0)
        )

        return regime_z.stack().to_frame("macro_regime")
