"""Tests for the intentionally narrow v0.1 research catalog."""

from __future__ import annotations

import pandas as pd
from factors.registry import FactorRegistry
from strategies.registry import StrategyRegistry


def test_v01_registry_exposes_only_price_based_research_objects() -> None:
    """Proxy fundamental, quality, and regime names must not be executable."""

    assert set(FactorRegistry.supported_names()) == {"momentum", "trend"}
    assert set(StrategyRegistry.supported_names()) == {
        "equal_weight_baseline",
        "momentum_rotation",
        "trend_filtered_momentum_rotation",
    }
    assert not FactorRegistry.is_supported("pe_ratio")
    assert not StrategyRegistry.is_supported("value_tilt")


def test_momentum_rotation_selects_top_assets_without_short_weights() -> None:
    """The v0.1 momentum strategy uses only completed prices and stays long-only."""

    dates = pd.date_range("2024-01-01", periods=5, freq="B")
    prices = pd.DataFrame(
        {
            "TOP": [100.0, 100.0, 110.0, 120.0, 140.0],
            "MIDDLE": [100.0, 100.0, 105.0, 110.0, 115.0],
            "BOTTOM": [100.0, 100.0, 99.0, 98.0, 97.0],
        },
        index=dates,
    )
    strategy = StrategyRegistry.get_strategy(
        "momentum_rotation",
        lookback_long=4,
        lookback_short=1,
        num_positions=2,
    )
    current_weights = pd.Series(0.0, index=prices.columns)
    factor_outputs = strategy.generate_factor_outputs(
        date=dates[-1],
        current_weights=current_weights,
        prices=prices,
    )

    weights = strategy.generate_target_weights(
        date=dates[-1],
        factor_exposures=factor_outputs,
        current_weights=current_weights,
        prices=prices,
    )

    assert weights["TOP"] == 0.5
    assert weights["MIDDLE"] == 0.5
    assert weights["BOTTOM"] == 0.0
    assert (weights >= 0).all()
    assert weights.sum() == 1.0
    assert factor_outputs["momentum"]["TOP"] > factor_outputs["momentum"]["MIDDLE"]


def test_equal_weight_baseline_uses_all_eligible_instruments() -> None:
    """The baseline must not depend on proxy factors or a ranking signal."""

    prices = pd.DataFrame(
        {"FIRST": [100.0], "SECOND": [200.0], "THIRD": [300.0]},
        index=pd.date_range("2024-01-01", periods=1, freq="B"),
    )
    strategy = StrategyRegistry.get_strategy("equal_weight_baseline")
    current_weights = pd.Series(0.0, index=prices.columns)
    factor_outputs = strategy.generate_factor_outputs(
        date=prices.index[-1],
        current_weights=current_weights,
        prices=prices,
    )

    weights = strategy.generate_target_weights(
        date=prices.index[-1],
        factor_exposures=factor_outputs,
        current_weights=current_weights,
        prices=prices,
    )

    assert weights.to_dict() == {"FIRST": 1 / 3, "SECOND": 1 / 3, "THIRD": 1 / 3}


def test_trend_filtered_rotation_excludes_downtrending_assets() -> None:
    """Momentum alone cannot select an ETF whose completed close is below trend."""

    dates = pd.date_range("2024-01-01", periods=5, freq="B")
    prices = pd.DataFrame(
        {
            "TOP": [100.0, 100.0, 110.0, 120.0, 140.0],
            "MIDDLE": [100.0, 100.0, 102.0, 105.0, 110.0],
            "FALLING": [100.0, 100.0, 140.0, 130.0, 120.0],
        },
        index=dates,
    )
    strategy = StrategyRegistry.get_strategy(
        "trend_filtered_momentum_rotation",
        lookback_long=4,
        lookback_short=1,
        trend_lookback=3,
        num_positions=2,
    )

    current_weights = pd.Series(0.0, index=prices.columns)
    factor_outputs = strategy.generate_factor_outputs(
        date=dates[-1],
        current_weights=current_weights,
        prices=prices,
    )
    weights = strategy.generate_target_weights(
        date=dates[-1],
        factor_exposures=factor_outputs,
        current_weights=current_weights,
        prices=prices,
    )

    assert weights["TOP"] == 0.5
    assert weights["MIDDLE"] == 0.5
    assert weights["FALLING"] == 0.0
    assert factor_outputs["trend"]["FALLING"] == 0.0
