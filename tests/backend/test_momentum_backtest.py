"""Regression tests for the momentum strategy's backtest integration."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from backtest.engine import VectorizedBacktest
from strategies.base import Strategy
from strategies.single_factor.momentum_rotation import MomentumRotationStrategy


def _wide_prices() -> pd.DataFrame:
    """Return a deterministic panel with cross-sectional momentum dispersion."""

    dates = pd.date_range("2020-01-01", periods=300, freq="B")
    tickers = [f"ETF_{index}" for index in range(10)]
    daily_returns = np.array([0.0002 + index * 0.0001 for index in range(len(tickers))])
    prices = 100 * np.cumprod(
        np.broadcast_to(1 + daily_returns, (len(dates), len(tickers))), axis=0
    )
    return pd.DataFrame(prices, index=dates, columns=tickers)


def _canonical_bars(prices: pd.DataFrame) -> pd.DataFrame:
    """Create complete canonical daily bars from a deterministic close panel."""

    bars = prices.stack().rename("close").to_frame()
    bars.index = bars.index.set_names(["date", "ticker"])
    bars["open"] = bars["close"]
    bars["high"] = bars["close"]
    bars["low"] = bars["close"]
    bars["volume"] = 1_000_000.0
    return bars[["open", "high", "low", "close", "volume"]]


def test_momentum_rotation_produces_long_only_targets_from_wide_prices() -> None:
    """The supported rotation strategy accepts the engine's wide history."""

    prices = _wide_prices()
    strategy = MomentumRotationStrategy(
        lookback_long=252,
        lookback_short=21,
        num_positions=3,
    )
    factor_outputs = strategy.generate_factor_outputs(
        date=prices.index[-1],
        current_weights=pd.Series(0.0, index=prices.columns),
        prices=prices,
    )

    target_weights = strategy.generate_target_weights(
        date=prices.index[-1],
        factor_exposures=factor_outputs,
        current_weights=pd.Series(0.0, index=prices.columns),
        prices=prices,
    )

    assert target_weights.index.tolist() == prices.columns.tolist()
    assert (target_weights > 0).any()
    assert (target_weights >= 0).all()
    assert target_weights.sum() == pytest.approx(1.0)


class _FailingStrategy(Strategy):
    """Test strategy that proves engine failures are not silently ignored."""

    @property
    def name(self) -> str:
        return "failing"

    @property
    def rebalancing_frequency(self) -> str:
        return "daily"

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        raise ValueError("intentional failure")


def test_backtest_surfaces_strategy_failures() -> None:
    """A failed strategy cannot silently become a zero-return backtest."""

    prices = _canonical_bars(_wide_prices().iloc[:5])

    with pytest.raises(RuntimeError, match="target-weight generation failed"):
        VectorizedBacktest(
            prices=prices, strategy=_FailingStrategy(), rebalancing="daily"
        ).run()


class _AlwaysLongStrategy(Strategy):
    """Minimal strategy used to verify execution timing and cash accounting."""

    @property
    def name(self) -> str:
        return "always_long"

    @property
    def rebalancing_frequency(self) -> str:
        return "daily"

    @property
    def max_position_size(self) -> float:
        return 1.0

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        return pd.Series(1.0, index=current_weights.index)


class _FactorDrivenStrategy(_AlwaysLongStrategy):
    """Minimal strategy that proves outputs are passed through and persisted."""

    def generate_factor_outputs(
        self,
        date: pd.Timestamp,
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> dict[str, pd.Series]:
        return {"test_signal": pd.Series(1.0, index=current_weights.index)}

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        return factor_exposures["test_signal"]


class _TurnoverLimitedStrategy(Strategy):
    """Moves from one ETF to another to exercise the actual turnover cap."""

    @property
    def name(self) -> str:
        return "turnover_limited"

    @property
    def rebalancing_frequency(self) -> str:
        return "daily"

    @property
    def max_position_size(self) -> float:
        return 1.0

    @property
    def max_turnover_annual(self) -> float:
        return 0.12

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        target = pd.Series(0.0, index=current_weights.index)
        target.iloc[0 if current_weights.sum() <= 1e-8 else 1] = 1.0
        return target


def test_backtest_fills_close_signal_at_next_open_with_cash_ledger() -> None:
    """A close signal must not receive the same-session close or open price."""

    dates = pd.date_range("2024-01-02", periods=3, freq="B")
    prices = pd.DataFrame(
        {
            "open": [100.0, 110.0, 121.0],
            "high": [100.0, 121.0, 121.0],
            "low": [100.0, 110.0, 121.0],
            "close": [100.0, 121.0, 121.0],
            "volume": [1_000_000.0, 1_000_000.0, 1_000_000.0],
        },
        index=pd.MultiIndex.from_product([dates, ["ETF"]], names=["date", "ticker"]),
    )

    results = VectorizedBacktest(
        prices=prices,
        strategy=_AlwaysLongStrategy(),
        rebalancing="daily",
        initial_capital=1_000.0,
        slippage_bps=0.0,
        transaction_costs=0.0,
    ).run()

    orders = results["orders"]
    fills = results["fills"]
    reconciliation = results["reconciliation"]

    assert orders.iloc[0]["signal_date"] == dates[0]
    assert orders.iloc[0]["order_time"] == "after_daily_close"
    assert orders.iloc[0]["execution_date"] == dates[1]
    assert fills.iloc[0]["signal_date"] == dates[0]
    assert fills.iloc[0]["fill_date"] == dates[1]
    assert fills.iloc[0]["fill_price"] == 110.0
    assert results["cash"].loc[dates[1]] == pytest.approx(0.0)
    assert results["portfolio_value"].loc[dates[1]] == pytest.approx(1_100.0)
    assert results["timing"]["order_time"] == "after_daily_close"
    assert results["rejected_orders"].empty
    assert reconciliation["reconciled"] is True
    assert reconciliation["ending_equity"] == pytest.approx(1_100.0)
    assert reconciliation["difference"] == pytest.approx(0.0)


class _ExitOnFinalSessionStrategy(_AlwaysLongStrategy):
    """Strategy that needs an exit on the final unexecutable decision date."""

    def generate_target_weights(
        self,
        date: pd.Timestamp,
        factor_exposures: dict[str, pd.Series],
        current_weights: pd.Series,
        prices: pd.DataFrame,
    ) -> pd.Series:
        target = 0.0 if len(prices) == 3 else 1.0
        return pd.Series(target, index=current_weights.index)


def test_backtest_records_final_session_order_without_a_next_open() -> None:
    """A decision on the final bar must not silently disappear."""

    dates = pd.date_range("2024-01-02", periods=3, freq="B")
    prices = pd.DataFrame(
        {
            "open": [100.0, 110.0, 121.0],
            "high": [100.0, 121.0, 121.0],
            "low": [100.0, 110.0, 121.0],
            "close": [100.0, 121.0, 121.0],
            "volume": [1_000_000.0, 1_000_000.0, 1_000_000.0],
        },
        index=pd.MultiIndex.from_product([dates, ["ETF"]], names=["date", "ticker"]),
    )

    results = VectorizedBacktest(
        prices=prices,
        strategy=_ExitOnFinalSessionStrategy(),
        rebalancing="daily",
        initial_capital=1_000.0,
        slippage_bps=0.0,
        transaction_costs=0.0,
    ).run()

    rejected_orders = results["rejected_orders"]
    assert len(rejected_orders) == 1
    assert rejected_orders.iloc[0]["signal_date"] == dates[-1]
    assert rejected_orders.iloc[0]["reason"] == "NO_NEXT_AVAILABLE_OPEN"


def test_weekly_rebalancing_uses_the_last_observed_session() -> None:
    """A Friday market holiday must not skip that week's rebalance decision."""

    sessions = pd.DatetimeIndex(
        [
            "2024-07-01",
            "2024-07-02",
            "2024-07-03",
            "2024-07-04",
            "2024-07-08",
            "2024-07-09",
        ]
    )
    backtest = VectorizedBacktest(
        prices=pd.DataFrame(),
        strategy=_AlwaysLongStrategy(),
        rebalancing="weekly",
    )

    assert backtest._get_rebalancing_dates(sessions) == [sessions[3], sessions[-1]]


def test_backtest_keeps_cash_non_negative_when_full_target_includes_fees() -> None:
    """A fully invested target must reserve enough cash for modeled fees."""

    dates = pd.date_range("2024-01-02", periods=2, freq="B")
    prices = pd.DataFrame(
        {
            "open": [100.0, 100.0],
            "high": [100.0, 100.0],
            "low": [100.0, 100.0],
            "close": [100.0, 100.0],
            "volume": [1_000_000.0, 1_000_000.0],
        },
        index=pd.MultiIndex.from_product([dates, ["ETF"]], names=["date", "ticker"]),
    )

    results = VectorizedBacktest(
        prices=prices,
        strategy=_AlwaysLongStrategy(),
        rebalancing="daily",
        initial_capital=1_000.0,
        slippage_bps=0.0,
        transaction_costs=0.001,
    ).run()

    assert results["cash"].loc[dates[-1]] >= 0.0
    assert results["fills"]["fee"].sum() == pytest.approx(1_000.0 * 0.001 / 1.001)
    assert results["reconciliation"]["reconciled"] is True


def test_backtest_records_factor_outputs_and_decision_targets() -> None:
    """Each decision must retain the factor values and target it actually used."""

    prices = _canonical_bars(_wide_prices().iloc[:3, :1])
    results = VectorizedBacktest(
        prices=prices,
        strategy=_FactorDrivenStrategy(),
        rebalancing="daily",
        initial_capital=1_000.0,
        slippage_bps=0.0,
        transaction_costs=0.0,
    ).run()

    factor_values = results["factor_values"]
    target_weights = results["target_weights"]
    assert set(factor_values["factor"]) == {"test_signal"}
    assert factor_values["value"].eq(1.0).all()
    assert target_weights["target_weight"].eq(1.0).all()


def test_backtest_enforces_turnover_and_records_pre_post_constraints() -> None:
    """Subsequent rebalances must obey the configured annual turnover budget."""

    dates = pd.date_range("2024-01-02", periods=3, freq="B")
    prices = pd.DataFrame(
        {
            "open": [100.0, 100.0, 100.0, 100.0, 100.0, 100.0],
            "high": [100.0] * 6,
            "low": [100.0] * 6,
            "close": [100.0] * 6,
            "volume": [1_000_000.0] * 6,
        },
        index=pd.MultiIndex.from_product(
            [dates, ["FIRST", "SECOND"]], names=["date", "ticker"]
        ),
    )

    results = VectorizedBacktest(
        prices=prices,
        strategy=_TurnoverLimitedStrategy(),
        rebalancing="daily",
        initial_capital=1_000.0,
        slippage_bps=0.0,
        transaction_costs=0.0,
    ).run()

    constraints = results["constraints"]
    pre_trade = constraints[constraints["stage"] == "pre_trade"]
    post_trade = constraints[constraints["stage"] == "post_trade"]
    limited_pre_trade = pre_trade[pre_trade["turnover_limited"]]

    assert len(limited_pre_trade) == 2
    assert (
        limited_pre_trade["turnover_after_limit"]
        <= limited_pre_trade["turnover_limit"] + 1e-8
    ).all()
    assert (post_trade["turnover_within_limit"]).all()
    assert results["metrics"]["turnover"] > 0
