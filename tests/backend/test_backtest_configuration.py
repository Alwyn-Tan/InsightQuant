"""Tests for immutable backtest execution configuration."""

from __future__ import annotations

import math

import pytest
from app.core.models import Strategy
from app.services.backtest_service import BacktestService


def _momentum_strategy() -> Strategy:
    return Strategy(
        name="momentum_rotation",
        parameters={"lookback_long": 252, "selection": {"count": 5}},
        rebalancing_frequency="monthly",
    )


def test_backtest_configuration_freezes_strategy_and_execution_defaults() -> None:
    """Queued work must retain the strategy version that was selected at submission."""

    strategy = _momentum_strategy()
    run_parameters = BacktestService._resolve_parameters({}, strategy)

    assert run_parameters["strategy_name"] == "momentum_rotation"
    assert run_parameters["strategy_parameters"] == {
        "lookback_long": 252,
        "selection": {"count": 5},
    }
    assert run_parameters["initial_capital"] == 1_000_000.0
    assert run_parameters["transaction_costs"] == 0.001
    assert run_parameters["slippage_bps"] == 5.0
    assert run_parameters["rebalancing"] == "monthly"

    run_parameters["strategy_parameters"]["selection"]["count"] = 3
    assert strategy.parameters == {"lookback_long": 252, "selection": {"count": 5}}


@pytest.mark.parametrize(
    ("parameter_name", "parameter_value", "message"),
    [
        ("initial_capital", math.nan, "initial_capital"),
        ("transaction_costs", math.inf, "transaction_costs"),
        ("slippage_bps", -1, "slippage_bps"),
    ],
)
def test_backtest_configuration_rejects_non_finite_or_invalid_costs(
    parameter_name: str,
    parameter_value: float,
    message: str,
) -> None:
    """Invalid cost inputs must fail before a task can enter the queue."""

    with pytest.raises(ValueError, match=message):
        BacktestService._resolve_parameters(
            {parameter_name: parameter_value}, _momentum_strategy()
        )
