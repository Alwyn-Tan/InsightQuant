"""Risk parity multi-factor strategy."""

import pandas as pd
import numpy as np

from strategies.base import Strategy
from factors.registry import FactorRegistry


class RiskParityStrategy(Strategy):
    """
    Risk parity multi-factor strategy.

    Allocates based on inverse volatility to equalize risk contribution.
    """

    def __init__(
        self,
        factor_names: list = None,
        lookback: int = 63,
        num_positions: int = 50,
        long_pct: float = 0.5,
        target_vol: float = 0.10,
    ):
        self.factor_names = factor_names or ["momentum", "pe_ratio", "roe"]
        self.lookback = lookback
        self.num_positions = num_positions
        self.long_pct = long_pct
        self.target_vol = target_vol

    @property
    def name(self) -> str:
        return f"risk_parity_{'_'.join(self.factor_names)}"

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
        """Generate risk parity weights."""
        if "close" in prices.columns:
            close = prices["close"].unstack(level="ticker")
        else:
            close = prices

        # Prepare data
        data = close.stack().to_frame("close").reset_index()
        data = data.rename(columns={"level_0": "date", "level_1": "ticker"})
        data = data.set_index(["date", "ticker"])

        # Compute factor scores
        combined_scores = pd.Series(0.0, index=close.columns)
        valid_factors = 0

        for factor_name in self.factor_names:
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

        # Select top assets
        ranked = combined_scores.rank(ascending=False)
        n = len(ranked)
        n_long = int(n * self.long_pct)

        selected = ranked <= n_long
        selected_tickers = close.columns[selected]

        if len(selected_tickers) == 0:
            return pd.Series(0.0, index=close.columns)

        # Calculate inverse volatility weights
        hist_returns = close[selected_tickers].pct_change().loc[:date]
        if len(hist_returns) < self.lookback:
            hist_returns = close[selected_tickers].pct_change()

        vol = hist_returns.iloc[-self.lookback:].std() * np.sqrt(252)
        inv_vol = 1.0 / (vol + 1e-6)

        # Risk parity weights
        weights = inv_vol / inv_vol.sum()
        weights = weights * (self.target_vol / (vol * weights).sum())

        # Normalize
        weights = weights / weights.sum()

        # Map back to full universe
        full_weights = pd.Series(0.0, index=close.columns)
        full_weights[selected_tickers] = weights

        return full_weights
