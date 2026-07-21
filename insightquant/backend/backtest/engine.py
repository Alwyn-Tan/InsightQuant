"""Vectorized backtest engine."""

from typing import Dict, List, Optional
import pandas as pd
import numpy as np

from strategies.base import Strategy
from backtest.execution.slippage import SlippageModel, FixedSlippage
from backtest.execution.fees import FeeModel, PercentageFee
from backtest.metrics.reporting import generate_metrics_report


class VectorizedBacktest:
    """
    Vectorized backtest engine for fast simulation.

    Simulates strategy execution over historical data
    using vectorized operations for speed.
    """

    def __init__(
        self,
        prices: pd.DataFrame,
        strategy: Strategy,
        rebalancing: str = "monthly",
        transaction_costs: float = 0.001,
        slippage_model: Optional[SlippageModel] = None,
        fee_model: Optional[FeeModel] = None,
        initial_capital: float = 1_000_000,
        benchmark: Optional[pd.Series] = None,
    ):
        self.prices = prices
        self.strategy = strategy
        self.rebalancing = rebalancing
        self.transaction_costs = transaction_costs
        self.slippage_model = slippage_model or FixedSlippage(bps=5.0)
        self.fee_model = fee_model or PercentageFee(commission_pct=transaction_costs)
        self.initial_capital = initial_capital
        self.benchmark = benchmark

    def run(self) -> Dict:
        """
        Run the backtest simulation.

        Returns
        -------
        dict
            Dictionary with backtest results:
            - portfolio_value: Series of portfolio values over time
            - trades: DataFrame of trades executed
            - metrics: Dict of performance metrics
        """
        close = self.prices["close"].unstack(level="ticker") if "close" in self.prices.columns else self.prices
        dates = close.index
        tickers = close.columns

        # Initialize
        portfolio_value = pd.Series(index=dates, dtype=float)
        portfolio_value.iloc[0] = self.initial_capital
        weights = pd.DataFrame(0.0, index=dates, columns=tickers)
        trades = []

        # Get rebalancing dates
        reb_dates = self._get_rebalancing_dates(dates)

        current_weights = pd.Series(0.0, index=tickers)
        cash = self.initial_capital

        for i, date in enumerate(dates):
            if i == 0:
                continue

            prev_date = dates[i - 1]
            prev_prices = close.loc[prev_date]
            curr_prices = close.loc[date]

            # Update portfolio value with price changes
            if current_weights.sum() > 0:
                position_values = current_weights * cash * (curr_prices / prev_prices)
                cash = position_values.sum()

            portfolio_value.loc[date] = cash

            # Rebalance if needed
            if date in reb_dates:
                # Get factor data up to this date
                hist_prices = close.loc[:date]

                # Generate target weights
                try:
                    target_weights = self.strategy.generate_target_weights(
                        date=date,
                        factor_exposures={},  # Will be populated by strategy
                        current_weights=current_weights,
                        prices=hist_prices,
                    )
                except Exception as e:
                    # If strategy fails, keep current weights
                    target_weights = current_weights.copy()

                # Apply constraints
                target_weights = self._apply_constraints(target_weights)

                # Calculate trades
                weight_changes = target_weights - current_weights
                notional_trades = np.abs(weight_changes) * cash

                # Apply slippage
                if hasattr(self.slippage_model, 'apply'):
                    execution_prices = self.slippage_model.apply(
                        prices=pd.DataFrame({"close": curr_prices}),
                        target_weights=target_weights,
                        current_weights=current_weights,
                        volumes=pd.Series(1e6, index=tickers),  # Dummy volume
                    )
                else:
                    execution_prices = curr_prices

                # Calculate fees
                if hasattr(self.fee_model, 'calculate'):
                    fees = self.fee_model.calculate(
                        prices=execution_prices,
                        weight_changes=weight_changes,
                        portfolio_value=cash,
                    )
                else:
                    fees = notional_trades.sum() * self.transaction_costs

                # Update cash and weights
                cash -= fees
                current_weights = target_weights.copy()

                # Record trades
                for ticker in tickers:
                    if abs(weight_changes[ticker]) > 1e-6:
                        trades.append({
                            "date": date,
                            "ticker": ticker,
                            "weight_change": weight_changes[ticker],
                            "notional": weight_changes[ticker] * cash,
                            "execution_price": execution_prices[ticker],
                            "fees": fees * abs(weight_changes[ticker]) / abs(weight_changes).sum() if abs(weight_changes).sum() > 0 else 0,
                        })

            weights.loc[date] = current_weights

        # Calculate metrics
        benchmark_value = None
        if self.benchmark is not None:
            benchmark_value = (1 + self.benchmark.loc[portfolio_value.index].fillna(0)).cumprod() * self.initial_capital

        metrics = generate_metrics_report(
            portfolio_value=portfolio_value,
            benchmark_value=benchmark_value,
        )

        trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()

        return {
            "portfolio_value": portfolio_value,
            "weights": weights,
            "trades": trades_df,
            "metrics": metrics,
        }

    def _get_rebalancing_dates(self, dates: pd.DatetimeIndex) -> List[pd.Timestamp]:
        """Get rebalancing dates based on frequency."""
        if self.rebalancing == "daily":
            return list(dates[1:])  # Every day except first
        elif self.rebalancing == "weekly":
            # Weekly on Fridays
            return [d for d in dates if d.dayofweek == 4]
        elif self.rebalancing == "monthly":
            # Monthly on last trading day of month
            return [d for i, d in enumerate(dates) if i == len(dates) - 1 or d.month != dates[i + 1].month]
        elif self.rebalancing == "quarterly":
            # Quarterly on last trading day of quarter
            return [d for i, d in enumerate(dates) if i == len(dates) - 1 or d.quarter != dates[i + 1].quarter]
        else:
            return list(dates[1:])

    def _apply_constraints(self, weights: pd.Series) -> pd.Series:
        """Apply portfolio constraints."""
        # Long only
        weights = weights.clip(lower=0)

        # Max position size
        max_pos = getattr(self.strategy, 'max_position_size', 0.05)
        weights = weights.clip(upper=max_pos)

        # Max sector exposure (simplified - would need sector mapping)
        max_sector = getattr(self.strategy, 'max_sector_exposure', 0.25)
        # For now, just cap individual positions
        weights = weights.clip(upper=max_sector)

        # Max turnover
        max_turnover = getattr(self.strategy, 'max_turnover_annual', 2.0)
        # Simplified: just normalize to sum to 1

        # Normalize to sum to 1 (or 0 if all zero)
        total = weights.sum()
        if total > 0:
            weights = weights / total

        return weights
