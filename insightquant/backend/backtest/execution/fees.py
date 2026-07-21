"""Backtest execution module - fee models."""

from typing import Protocol
import pandas as pd
import numpy as np


class FeeModel(Protocol):
    """Protocol for fee models."""

    def calculate(
        self,
        prices: pd.Series,
        weight_changes: pd.Series,
        portfolio_value: float,
    ) -> float:
        """
        Calculate total fees for a rebalancing.

        Parameters
        ----------
        prices : pd.Series
            Current prices.
        weight_changes : pd.Series
            Weight changes for each asset.
        portfolio_value : float
            Current portfolio value.

        Returns
        --------
        float
            Total fees.
        """
        ...


class FixedFee:
    """Fixed fee per trade."""

    def __init__(self, per_trade: float = 1.0, per_share: float = 0.0):
        self.per_trade = per_trade
        self.per_share = per_share

    def calculate(
        self,
        prices: pd.Series,
        weight_changes: pd.Series,
        portfolio_value: float,
    ) -> float:
        """Calculate fixed fees."""
        trades = np.abs(weight_changes)
        num_trades = (trades > 1e-6).sum()
        shares_traded = (trades * portfolio_value / (prices + 1e-6)).sum()
        return num_trades * self.per_trade + shares_traded * self.per_share


class PercentageFee:
    """Percentage-based fee (commission + spread)."""

    def __init__(self, commission_pct: float = 0.001, spread_pct: float = 0.0):
        self.commission_pct = commission_pct
        self.spread_pct = spread_pct

    def calculate(
        self,
        prices: pd.Series,
        weight_changes: pd.Series,
        portfolio_value: float,
    ) -> float:
        """Calculate percentage fees."""
        notional_traded = np.abs(weight_changes).sum() * portfolio_value
        total_pct = self.commission_pct + self.spread_pct
        return notional_traded * total_pct


class TieredFee:
    """Tiered fee model based on trade size."""

    def __init__(
        self,
        tiers: list = None,
    ):
        # Default tiers: [threshold, commission_pct]
        self.tiers = tiers or [
            (0, 0.001),          # Base tier: 0.1%
            (100_000, 0.0008),   # $100k+: 0.08%
            (500_000, 0.0005),   # $500k+: 0.05%
            (1_000_000, 0.0003), # $1M+: 0.03%
        ]

    def calculate(
        self,
        prices: pd.Series,
        weight_changes: pd.Series,
        portfolio_value: float,
    ) -> float:
        """Calculate tiered fees."""
        notional_traded = np.abs(weight_changes).sum() * portfolio_value

        # Find applicable tier
        commission_pct = self.tiers[0][1]
        for threshold, pct in self.tiers:
            if notional_traded >= threshold:
                commission_pct = pct
            else:
                break

        return notional_traded * commission_pct
