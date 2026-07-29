"""Daily-bar research backtest with next-open execution and a cash ledger."""

from __future__ import annotations

import numpy as np
import pandas as pd

from backtest.metrics.reporting import generate_metrics_report
from strategies.base import Strategy


class VectorizedBacktest:
    """Simulate long-only ETF research strategies against immutable daily bars.

    Signals are evaluated after a completed daily close and submitted for the
    next available daily open. Positions are represented as fractional shares,
    with end-of-day values marked at close. This is a research estimate, not an
    event-by-event broker simulator.
    """

    def __init__(
        self,
        prices: pd.DataFrame,
        strategy: Strategy,
        rebalancing: str = "monthly",
        transaction_costs: float = 0.001,
        slippage_bps: float = 5.0,
        initial_capital: float = 1_000_000,
        benchmark: pd.Series | None = None,
    ) -> None:
        self.prices = prices
        self.strategy = strategy
        self.rebalancing = rebalancing
        self.transaction_costs = transaction_costs
        self.slippage_bps = slippage_bps
        self.initial_capital = initial_capital
        self.benchmark = benchmark

    def run(self) -> dict[str, object]:
        """Run the next-open simulation and return ledger artifacts and metrics."""

        open_prices, close_prices = self._market_panels()
        dates = close_prices.index
        tickers = close_prices.columns
        rebalance_dates = set(self._get_rebalancing_dates(dates))

        cash = float(self.initial_capital)
        shares = pd.Series(0.0, index=tickers)
        pending_target_weights: pd.Series | None = None
        pending_signal_date: pd.Timestamp | None = None
        pending_pre_trade_constraint: dict[str, object] | None = None

        portfolio_values = pd.Series(index=dates, dtype=float)
        cash_values = pd.Series(index=dates, dtype=float)
        weights = pd.DataFrame(0.0, index=dates, columns=tickers)
        holdings_values = pd.DataFrame(0.0, index=dates, columns=tickers)
        orders: list[dict[str, object]] = []
        rejected_orders: list[dict[str, object]] = []
        fills: list[dict[str, object]] = []
        factor_values: list[dict[str, object]] = []
        target_weights: list[dict[str, object]] = []
        constraints: list[dict[str, object]] = []

        for index, current_date in enumerate(dates):
            opening_prices = open_prices.loc[current_date]
            closing_prices = close_prices.loc[current_date]

            if pending_target_weights is not None:
                cash, shares, execution_fills, post_trade_constraint = self._execute_pending_target(
                    current_date=current_date,
                    signal_date=pending_signal_date,
                    cash=cash,
                    shares=shares,
                    target_weights=pending_target_weights,
                    opening_prices=opening_prices,
                    pre_trade_constraint=pending_pre_trade_constraint,
                )
                fills.extend(execution_fills)
                constraints.append(post_trade_constraint)
                pending_target_weights = None
                pending_signal_date = None
                pending_pre_trade_constraint = None

            holdings_value = shares * closing_prices
            portfolio_value = float(cash + holdings_value.sum())
            if portfolio_value <= 0:
                raise RuntimeError(f"Portfolio equity is non-positive on {current_date}")
            portfolio_values.loc[current_date] = portfolio_value
            cash_values.loc[current_date] = cash
            holdings_values.loc[current_date] = holdings_value
            weights.loc[current_date] = holdings_value / portfolio_value

            # A close-generated signal is eligible to fill only on the next bar.
            if current_date in rebalance_dates:
                target, factor_outputs, pre_trade_constraint = self._generate_target_weights(
                    current_date=current_date,
                    close_history=close_prices.loc[:current_date],
                    current_weights=weights.loc[current_date],
                )
                pre_trade_constraint["decision_date"] = current_date
                constraints.append(pre_trade_constraint)
                factor_values.extend(
                    self._factor_records(current_date, factor_outputs, tickers)
                )
                target_weights.extend(self._target_records(current_date, target, tickers))
                weight_changes = target - weights.loc[current_date]
                if index == len(dates) - 1:
                    pre_trade_constraint["status"] = "unexecuted_no_next_open"
                    for ticker in tickers[weight_changes.abs() > 1e-8]:
                        rejected_orders.append(
                            {
                                "signal_date": current_date,
                                "decision_date": current_date,
                                "order_time": "after_daily_close",
                                "ticker": ticker,
                                "current_weight": float(weights.loc[current_date, ticker]),
                                "target_weight": float(target[ticker]),
                                "reason": "NO_NEXT_AVAILABLE_OPEN",
                            }
                        )
                    continue

                next_date = dates[index + 1]
                for ticker in tickers[weight_changes.abs() > 1e-8]:
                    orders.append(
                        {
                            "signal_date": current_date,
                            "decision_date": current_date,
                            "order_time": "after_daily_close",
                            "execution_date": next_date,
                            "ticker": ticker,
                            "current_weight": float(weights.loc[current_date, ticker]),
                            "target_weight": float(target[ticker]),
                        }
                    )
                pending_target_weights = target
                pending_signal_date = current_date
                pending_pre_trade_constraint = pre_trade_constraint

        reconciliation = self._reconcile(
            cash=cash,
            shares=shares,
            closing_prices=close_prices.iloc[-1],
            marked_equity=float(portfolio_values.iloc[-1]),
            fills=fills,
        )
        benchmark_value = self._benchmark_value(portfolio_values)
        metrics = generate_metrics_report(
            portfolio_value=portfolio_values,
            benchmark_value=benchmark_value,
        )
        self._add_turnover_metrics(metrics, constraints, portfolio_values.index)
        fills_frame = pd.DataFrame(fills)
        return {
            "portfolio_value": portfolio_values,
            "cash": cash_values,
            "weights": weights,
            "holdings": holdings_values,
            "orders": pd.DataFrame(orders),
            "rejected_orders": pd.DataFrame(rejected_orders),
            "fills": fills_frame,
            "factor_values": pd.DataFrame(factor_values),
            "target_weights": pd.DataFrame(target_weights),
            "constraints": pd.DataFrame(constraints),
            # Retained for existing callers; fills are the executed trades.
            "trades": fills_frame.copy(),
            "metrics": metrics,
            "timing": {
                "signal_time": "completed_daily_close",
                "decision_time": "after_daily_close",
                "order_time": "after_daily_close",
                "fill_time": "next_available_daily_open",
            },
            "reconciliation": reconciliation,
            "output_label": "RESEARCH_ESTIMATE",
        }

    def _reconcile(
        self,
        *,
        cash: float,
        shares: pd.Series,
        closing_prices: pd.Series,
        marked_equity: float,
        fills: list[dict[str, object]],
    ) -> dict[str, float | bool]:
        """Verify the final close mark matches the cash/share ledger exactly enough."""

        ending_holdings_value = float((shares * closing_prices).sum())
        ending_equity = float(cash + ending_holdings_value)
        difference = ending_equity - marked_equity
        tolerance = max(1e-8, abs(marked_equity) * 1e-10)
        reconciled = abs(difference) <= tolerance
        if not reconciled:
            raise RuntimeError(
                "Final ledger reconciliation failed: "
                f"difference={difference:.12f}, tolerance={tolerance:.12f}"
            )
        modeled_fees = float(sum(float(fill["fee"]) for fill in fills))
        return {
            "initial_cash": float(self.initial_capital),
            "ending_cash": float(cash),
            "ending_holdings_value": ending_holdings_value,
            "ending_equity": ending_equity,
            "marked_equity": marked_equity,
            "difference": difference,
            "tolerance": tolerance,
            "modeled_fees": modeled_fees,
            "reconciled": reconciled,
        }

    def _market_panels(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Return complete daily open and close panels from canonical bars."""

        required_columns = {"open", "close"}
        if not required_columns.issubset(self.prices.columns):
            raise ValueError(
                "Next-open simulation requires canonical bars with open and close columns"
            )
        if not isinstance(self.prices.index, pd.MultiIndex) or "ticker" not in self.prices.index.names:
            raise ValueError("Canonical bars must use a MultiIndex with a ticker level")

        date_level = "date" if "date" in self.prices.index.names else self.prices.index.names[0]
        open_prices = self.prices["open"].unstack(level="ticker").sort_index()
        close_prices = self.prices["close"].unstack(level="ticker").sort_index()
        if open_prices.empty or close_prices.empty:
            raise ValueError("Canonical bars contain no executable prices")
        if open_prices.isna().any().any() or close_prices.isna().any().any():
            raise ValueError("Canonical bars contain missing open or close values")
        if open_prices.index.name != date_level:
            raise ValueError("Canonical bar date level is inconsistent")
        return open_prices, close_prices

    def _generate_target_weights(
        self,
        current_date: pd.Timestamp,
        close_history: pd.DataFrame,
        current_weights: pd.Series,
    ) -> tuple[pd.Series, dict[str, pd.Series], dict[str, object]]:
        """Generate and constrain a close-based target without hiding failures."""

        try:
            factor_outputs = self.strategy.generate_factor_outputs(
                date=current_date,
                current_weights=current_weights,
                prices=close_history,
            )
            target_weights = self.strategy.generate_target_weights(
                date=current_date,
                factor_exposures=factor_outputs,
                current_weights=current_weights,
                prices=close_history,
            )
        except Exception as error:
            raise RuntimeError(
                f"Strategy target-weight generation failed on {current_date}: {error}"
            ) from error
        constrained_target, constraint_record = self._apply_constraints(
            target_weights.reindex(current_weights.index, fill_value=0.0),
            current_weights,
        )
        return constrained_target, factor_outputs, constraint_record

    @staticmethod
    def _factor_records(
        decision_date: pd.Timestamp,
        factor_outputs: dict[str, pd.Series],
        tickers: pd.Index,
    ) -> list[dict[str, object]]:
        """Flatten named factor outputs into durable per-instrument records."""

        return [
            {
                "decision_date": decision_date,
                "factor": factor_name,
                "ticker": ticker,
                "value": value,
            }
            for factor_name, values in factor_outputs.items()
            for ticker, value in values.reindex(tickers).items()
        ]

    @staticmethod
    def _target_records(
        decision_date: pd.Timestamp,
        target: pd.Series,
        tickers: pd.Index,
    ) -> list[dict[str, object]]:
        """Flatten each decision target into durable per-instrument records."""

        return [
            {
                "decision_date": decision_date,
                "ticker": ticker,
                "target_weight": value,
            }
            for ticker, value in target.reindex(tickers).items()
        ]

    def _execute_pending_target(
        self,
        current_date: pd.Timestamp,
        signal_date: pd.Timestamp | None,
        cash: float,
        shares: pd.Series,
        target_weights: pd.Series,
        opening_prices: pd.Series,
        pre_trade_constraint: dict[str, object] | None,
    ) -> tuple[float, pd.Series, list[dict[str, object]], dict[str, object]]:
        """Fill a close-generated target at the next day's open with modeled costs."""

        opening_equity = float(cash + (shares * opening_prices).sum())
        current_weights = (shares * opening_prices) / opening_equity
        target_scale = 1.0
        cash_after, desired_shares, execution_prices, share_changes, fees = self._simulate_execution(
            target_weights=target_weights,
            current_weights=current_weights,
            opening_prices=opening_prices,
            opening_equity=opening_equity,
            cash=cash,
            shares=shares,
        )
        if cash_after < -1e-6:
            # Fill sells and scale buys/targets down just enough to fund modeled
            # fees. This keeps the ledger cash-constrained without inventing debt.
            lower_scale = 0.0
            upper_scale = 1.0
            for _ in range(60):
                scale = (lower_scale + upper_scale) / 2
                candidate = self._simulate_execution(
                    target_weights=target_weights * scale,
                    current_weights=current_weights,
                    opening_prices=opening_prices,
                    opening_equity=opening_equity,
                    cash=cash,
                    shares=shares,
                )
                if candidate[0] >= -1e-6:
                    lower_scale = scale
                    cash_after, desired_shares, execution_prices, share_changes, fees = candidate
                else:
                    upper_scale = scale
            if lower_scale == 0.0 and cash_after < -1e-6:
                raise RuntimeError(
                    f"Insufficient cash for target execution on {current_date}: {cash_after:.6f}"
                )
            target_scale = lower_scale

        fills: list[dict[str, object]] = []
        total_notional = float((share_changes.abs() * execution_prices).sum())
        for ticker in share_changes.index[share_changes.abs() > 1e-10]:
            notional = float(share_changes[ticker] * execution_prices[ticker])
            fills.append(
                {
                    "signal_date": signal_date,
                    "fill_date": current_date,
                    "ticker": ticker,
                    "side": "BUY" if share_changes[ticker] > 0 else "SELL",
                    "shares": float(abs(share_changes[ticker])),
                    "fill_price": float(execution_prices[ticker]),
                    "notional": notional,
                    "fee": fees * abs(notional) / total_notional if total_notional else 0.0,
                }
            )
        actual_weights = desired_shares * execution_prices / opening_equity
        actual_turnover = self._turnover(current_weights, actual_weights)
        turnover_limit = (
            pre_trade_constraint.get("turnover_limit")
            if pre_trade_constraint is not None
            else None
        )
        initial_deployment = bool(
            pre_trade_constraint.get("initial_deployment", False)
            if pre_trade_constraint is not None
            else False
        )
        post_trade_constraint = {
            "stage": "post_trade",
            "signal_date": signal_date,
            "execution_date": current_date,
            "actual_turnover": actual_turnover,
            "turnover_limit": turnover_limit,
            "turnover_within_limit": initial_deployment
            or turnover_limit is None
            or actual_turnover <= float(turnover_limit) + 1e-8,
            "target_scale_for_cash": target_scale,
            "modeled_fees": fees,
            "cash_after": max(cash_after, 0.0),
        }
        return max(cash_after, 0.0), desired_shares, fills, post_trade_constraint

    def _simulate_execution(
        self,
        *,
        target_weights: pd.Series,
        current_weights: pd.Series,
        opening_prices: pd.Series,
        opening_equity: float,
        cash: float,
        shares: pd.Series,
    ) -> tuple[float, pd.Series, pd.Series, pd.Series, float]:
        """Calculate one cash-ledger execution without committing its result."""

        weight_changes = target_weights - current_weights
        execution_prices = opening_prices * (
            1 + (self.slippage_bps / 10_000) * np.sign(weight_changes)
        )
        desired_shares = target_weights * opening_equity / execution_prices
        share_changes = desired_shares - shares
        executed_weights = share_changes * execution_prices / opening_equity
        fees = float(executed_weights.abs().sum() * opening_equity * self.transaction_costs)
        cash_after = float(cash - (share_changes * execution_prices).sum() - fees)
        return cash_after, desired_shares, execution_prices, share_changes, fees

    def _benchmark_value(self, portfolio_value: pd.Series) -> pd.Series | None:
        """Convert optional benchmark returns into a comparable equity curve."""

        if self.benchmark is None:
            return None
        return (1 + self.benchmark.loc[portfolio_value.index].fillna(0)).cumprod() * self.initial_capital

    def _get_rebalancing_dates(self, dates: pd.DatetimeIndex) -> list[pd.Timestamp]:
        """Return rebalance decision dates using observed market sessions."""

        if self.rebalancing == "daily":
            return list(dates)
        if self.rebalancing == "weekly":
            return list(
                dates.to_series()
                .groupby(dates.to_period("W-FRI"), sort=False)
                .max()
            )
        if self.rebalancing == "monthly":
            return [
                current_date
                for index, current_date in enumerate(dates)
                if index == len(dates) - 1 or current_date.month != dates[index + 1].month
            ]
        if self.rebalancing == "quarterly":
            return [
                current_date
                for index, current_date in enumerate(dates)
                if index == len(dates) - 1 or current_date.quarter != dates[index + 1].quarter
            ]
        raise ValueError(f"Unsupported rebalancing frequency: {self.rebalancing}")

    def _apply_constraints(
        self,
        weights: pd.Series,
        current_weights: pd.Series,
    ) -> tuple[pd.Series, dict[str, object]]:
        """Apply long-only, position, and turnover constraints before ordering."""

        requested = weights.reindex(current_weights.index, fill_value=0.0)
        constrained = requested.clip(lower=0.0)
        max_position_size = float(getattr(self.strategy, "max_position_size", 0.05))
        constrained = constrained.clip(upper=max_position_size)
        total_weight = float(constrained.sum())
        if total_weight > 1.0:
            constrained = constrained / total_weight
        turnover_before_limit = self._turnover(current_weights, constrained)
        initial_deployment = float(current_weights.sum()) <= 1e-8
        turnover_limit = None if initial_deployment else self._turnover_limit()
        turnover_limited = turnover_limit is not None and turnover_before_limit > turnover_limit
        if turnover_limited:
            constrained = current_weights + (
                constrained - current_weights
            ) * (turnover_limit / turnover_before_limit)
        turnover_after_limit = self._turnover(current_weights, constrained)
        record = {
            "stage": "pre_trade",
            "requested_gross_weight": float(requested.clip(lower=0.0).sum()),
            "constrained_gross_weight": float(constrained.sum()),
            "max_position_size": max_position_size,
            "max_turnover_annual": float(getattr(self.strategy, "max_turnover_annual", 2.0)),
            "initial_deployment": initial_deployment,
            "turnover_before_limit": turnover_before_limit,
            "turnover_limit": turnover_limit,
            "turnover_after_limit": turnover_after_limit,
            "turnover_limited": turnover_limited,
            "status": "pending_execution",
        }
        return constrained, record

    @staticmethod
    def _turnover(current_weights: pd.Series, target_weights: pd.Series) -> float:
        """Return one-way portfolio turnover from aligned portfolio weights."""

        return float((target_weights - current_weights).abs().sum() / 2)

    def _turnover_limit(self) -> float:
        """Convert the strategy's annual turnover limit to a rebalance limit."""

        periods_per_year = {"daily": 252, "weekly": 52, "monthly": 12, "quarterly": 4}
        return float(getattr(self.strategy, "max_turnover_annual", 2.0)) / periods_per_year[
            self.rebalancing
        ]

    @staticmethod
    def _add_turnover_metrics(
        metrics: dict[str, object],
        constraints: list[dict[str, object]],
        dates: pd.DatetimeIndex,
    ) -> None:
        """Add actual fill turnover and its annualized estimate to result metrics."""

        actual_turnovers = [
            float(record["actual_turnover"])
            for record in constraints
            if record.get("stage") == "post_trade"
        ]
        total_turnover = sum(actual_turnovers)
        years = max(len(dates) / 252, 1 / 252)
        metrics["turnover"] = round(total_turnover, 4)
        metrics["annualized_turnover"] = round(total_turnover / years, 4)
