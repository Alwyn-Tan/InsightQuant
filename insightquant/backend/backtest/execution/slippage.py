"""Backtest execution module - slippage models."""

from typing import Protocol
import pandas as pd
import numpy as np


class SlippageModel(Protocol):
    """Protocol for slippage models."""

    def apply(
        self,
        prices: pd.DataFrame,
        target_weights: pd.Series,
        current_weights: pd.Series,
        volumes: pd.Series,
    ) -> pd.Series:
        """
        Apply slippage to execution prices.

        Parameters
        ----------
        prices : pd.DataFrame
            Current prices (close, open, high, low).
        target_weights : pd.Series
            Target portfolio weights.
        current_weights : pd.Series
            Current portfolio weights.
        volumes : pd.Series
            Trading volumes.

        Returns
        --------
        pd.Series
            Effective execution prices after slippage.
        """
        ...


class FixedSlippage:
    """Fixed bps slippage model."""

    def __init__(self, bps: float = 5.0):
        self.bps = bps / 10000  # Convert to decimal

    def apply(
        self,
        prices: pd.DataFrame,
        target_weights: pd.Series,
        current_weights: pd.Series,
        volumes: pd.Series,
    ) -> pd.Series:
        """Apply fixed bps slippage."""
        close = prices["close"] if isinstance(prices, pd.DataFrame) else prices
        slippage = close * self.bps
        # Assume we buy at higher price, sell at lower price
        weight_changes = target_weights - current_weights
        execution_prices = close + slippage * np.sign(weight_changes)
        return execution_prices


class VolumeBasedSlippage:
    """Volume-based slippage model."""

    def __init__(self, base_bps: float = 2.0, volume_impact: float = 0.1):
        self.base_bps = base_bps / 10000
        self.volume_impact = volume_impact

    def apply(
        self,
        prices: pd.DataFrame,
        target_weights: pd.Series,
        current_weights: pd.Series,
        volumes: pd.Series,
    ) -> pd.Series:
        """Apply volume-based slippage."""
        close = prices["close"] if isinstance(prices, pd.DataFrame) else prices
        weight_changes = target_weights - current_weights
        notional_trades = np.abs(weight_changes) * close.sum()  # Approximate

        # Slippage increases with trade size relative to volume
        volume_ratio = notional_trades / (volumes + 1e-6)
        slippage = close * (self.base_bps + self.volume_impact * volume_ratio)

        execution_prices = close + slippage * np.sign(weight_changes)
        return execution_prices


class NoSlippage:
    """No slippage model (for testing)."""

    def apply(
        self,
        prices: pd.DataFrame,
        target_weights: pd.Series,
        current_weights: pd.Series,
        volumes: pd.Series,
    ) -> pd.Series:
        """Return prices unchanged."""
        return prices["close"] if isinstance(prices, pd.DataFrame) else prices
