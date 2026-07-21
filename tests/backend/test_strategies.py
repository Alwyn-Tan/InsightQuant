"""Tests for strategy implementations."""

import pytest
import pandas as pd

from strategies.single_factor.momentum_tilt import MomentumTiltStrategy
from strategies.single_factor.value_tilt import ValueTiltStrategy
from strategies.multi_factor.equal_weight import EqualWeightStrategy
from strategies.multi_factor.risk_parity import RiskParityStrategy
from strategies.tactical.defensive_rotation import DefensiveRotationStrategy
from strategies.registry import StrategyRegistry


class TestMomentumTiltStrategy:
    """Tests for MomentumTiltStrategy."""

    def test_init(self):
        strategy = MomentumTiltStrategy(num_positions=50)
        assert strategy.num_positions == 50

    def test_name(self):
        strategy = MomentumTiltStrategy()
        assert "momentum_tilt" in strategy.name

    def test_rebalancing_frequency(self):
        strategy = MomentumTiltStrategy()
        assert strategy.rebalancing_frequency == "monthly"

    def test_generate_weights(self, sample_prices):
        strategy = MomentumTiltStrategy(num_positions=3)
        current_weights = pd.Series(0.0, index=sample_prices.columns)

        weights = strategy.generate_target_weights(
            date=sample_prices.index[-1],
            factor_exposures={},
            current_weights=current_weights,
            prices=sample_prices,
        )

        assert isinstance(weights, pd.Series)
        assert len(weights) == len(sample_prices.columns)
        assert abs(weights.sum() - 1.0) < 0.01 or weights.sum() == 0


class TestValueTiltStrategy:
    """Tests for ValueTiltStrategy."""

    def test_init(self):
        strategy = ValueTiltStrategy(num_positions=50)
        assert strategy.num_positions == 50

    def test_name(self):
        strategy = ValueTiltStrategy()
        assert strategy.name == "value_tilt"

    def test_generate_weights(self, sample_prices):
        strategy = ValueTiltStrategy(num_positions=3)
        current_weights = pd.Series(0.0, index=sample_prices.columns)

        weights = strategy.generate_target_weights(
            date=sample_prices.index[-1],
            factor_exposures={},
            current_weights=current_weights,
            prices=sample_prices,
        )

        assert isinstance(weights, pd.Series)
        assert len(weights) == len(sample_prices.columns)


class TestEqualWeightStrategy:
    """Tests for EqualWeightStrategy."""

    def test_init(self):
        strategy = EqualWeightStrategy(factor_names=["momentum", "pe_ratio"])
        assert strategy.factor_names == ["momentum", "pe_ratio"]

    def test_generate_weights(self, sample_prices):
        strategy = EqualWeightStrategy(factor_names=["momentum"], num_positions=3)
        current_weights = pd.Series(0.0, index=sample_prices.columns)

        weights = strategy.generate_target_weights(
            date=sample_prices.index[-1],
            factor_exposures={},
            current_weights=current_weights,
            prices=sample_prices,
        )

        assert isinstance(weights, pd.Series)
        assert len(weights) == len(sample_prices.columns)


class TestRiskParityStrategy:
    """Tests for RiskParityStrategy."""

    def test_init(self):
        strategy = RiskParityStrategy(factor_names=["momentum"])
        assert strategy.factor_names == ["momentum"]

    def test_generate_weights(self, sample_prices):
        strategy = RiskParityStrategy(factor_names=["momentum"], num_positions=3)
        current_weights = pd.Series(0.0, index=sample_prices.columns)

        weights = strategy.generate_target_weights(
            date=sample_prices.index[-1],
            factor_exposures={},
            current_weights=current_weights,
            prices=sample_prices,
        )

        assert isinstance(weights, pd.Series)
        assert len(weights) == len(sample_prices.columns)


class TestDefensiveRotationStrategy:
    """Tests for DefensiveRotationStrategy."""

    def test_init(self):
        strategy = DefensiveRotationStrategy(num_positions=50)
        assert strategy.num_positions == 50

    def test_name(self):
        strategy = DefensiveRotationStrategy()
        assert strategy.name == "defensive_rotation"

    def test_rebalancing_frequency(self):
        strategy = DefensiveRotationStrategy()
        assert strategy.rebalancing_frequency == "weekly"

    def test_generate_weights(self, sample_prices):
        strategy = DefensiveRotationStrategy(num_positions=3)
        current_weights = pd.Series(0.0, index=sample_prices.columns)

        weights = strategy.generate_target_weights(
            date=sample_prices.index[-1],
            factor_exposures={},
            current_weights=current_weights,
            prices=sample_prices,
        )

        assert isinstance(weights, pd.Series)
        assert len(weights) == len(sample_prices.columns)


class TestStrategyRegistry:
    """Tests for StrategyRegistry."""

    def test_get_strategy(self):
        strategy = StrategyRegistry.get_strategy("momentum_tilt")
        assert isinstance(strategy, MomentumTiltStrategy)

    def test_get_strategy_invalid(self):
        with pytest.raises(ValueError):
            StrategyRegistry.get_strategy("invalid_strategy")

    def test_list_strategies(self):
        strategies = StrategyRegistry.list_strategies()
        assert "momentum_tilt" in strategies
        assert "value_tilt" in strategies
