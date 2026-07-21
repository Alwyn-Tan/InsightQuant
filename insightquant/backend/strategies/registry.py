"""Strategy registry and factory."""

from typing import Dict, Type

from strategies.base import Strategy
from strategies.single_factor.momentum_tilt import MomentumTiltStrategy
from strategies.single_factor.value_tilt import ValueTiltStrategy
from strategies.multi_factor.equal_weight import EqualWeightStrategy
from strategies.multi_factor.risk_parity import RiskParityStrategy
from strategies.tactical.defensive_rotation import DefensiveRotationStrategy


class StrategyRegistry:
    """Registry of all available strategies."""

    _strategies: Dict[str, Type[Strategy]] = {
        "momentum_tilt": MomentumTiltStrategy,
        "value_tilt": ValueTiltStrategy,
        "equal_weight": EqualWeightStrategy,
        "risk_parity": RiskParityStrategy,
        "defensive_rotation": DefensiveRotationStrategy,
    }

    @classmethod
    def get_strategy(cls, name: str, **kwargs) -> Strategy:
        """Get a strategy instance by name."""
        if name not in cls._strategies:
            raise ValueError(f"Unknown strategy: {name}. Available: {list(cls._strategies.keys())}")
        return cls._strategies[name](**kwargs)

    @classmethod
    def list_strategies(cls) -> Dict[str, str]:
        """List all available strategy names and descriptions."""
        return {
            name: strategy_class.__doc__.strip().split("\n")[0] if strategy_class.__doc__ else "No description"
            for name, strategy_class in cls._strategies.items()
        }

    @classmethod
    def register_strategy(cls, name: str, strategy_class: Type[Strategy]) -> None:
        """Register a new strategy."""
        cls._strategies[name] = strategy_class
