"""Base strategy class."""

from abc import ABC, abstractmethod

import pandas as pd


class Strategy(ABC):
    """Abstract base class for all strategies."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable strategy name."""
        pass

    @property
    @abstractmethod
    def rebalancing_frequency(self) -> str:
        """slow (monthly), medium (weekly), fast (daily)"""
        pass

    @property
    def max_turnover_annual(self) -> float:
        """Maximum annual turnover (e.g., 2.0 = 200%)."""
        return 2.0

    @property
    def max_position_size(self) -> float:
        """Maximum weight for any single position."""
        return 0.05  # 5%

    def generate_factor_outputs(
        self,
        date: pd.Timestamp,
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> dict[str, pd.Series]:
        """Return named, decision-time factor outputs consumed by this strategy.

        Strategies without a factor signal can return an empty dictionary. The
        engine persists every returned series alongside the target it informed.
        """

        return {}

    @abstractmethod
    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        """
        Generate target portfolio weights for the given date.

        Parameters
        ----------
        date : pd.Timestamp
            Current rebalancing date.
        factor_exposures : dict[str, pd.Series]
            Dictionary of factor_name → factor values for this date.
        current_weights : pd.Series
            Current portfolio weights (index = tickers).
        prices : pd.DataFrame
            Price history up to this date.

        Returns
        -------
        pd.Series
            Target weights (index = tickers, values sum to ~1.0).
        """
        pass
