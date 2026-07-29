"""Strategy registry and factory."""

from strategies.base import Strategy
from strategies.baselines.equal_weight import EqualWeightBaselineStrategy
from strategies.single_factor.momentum_rotation import MomentumRotationStrategy
from strategies.tactical.trend_filtered_momentum_rotation import (
    TrendFilteredMomentumRotationStrategy,
)


class StrategyRegistry:
    """Registry of v0.1-supported, price-based strategies only."""

    _strategies: dict[str, type[Strategy]] = {
        "momentum_rotation": MomentumRotationStrategy,
        "trend_filtered_momentum_rotation": TrendFilteredMomentumRotationStrategy,
        "equal_weight_baseline": EqualWeightBaselineStrategy,
    }

    @classmethod
    def get_strategy(cls, name: str, **kwargs) -> Strategy:
        """Get a strategy instance by name."""
        if name not in cls._strategies:
            raise ValueError(f"Unknown strategy: {name}. Available: {list(cls._strategies.keys())}")
        return cls._strategies[name](**kwargs)

    @classmethod
    def is_supported(cls, name: str) -> bool:
        """Return whether a strategy belongs to the executable v0.1 catalog."""

        return name in cls._strategies

    @classmethod
    def supported_names(cls) -> tuple[str, ...]:
        """Return stable v0.1 strategy names for persistence filters."""

        return tuple(cls._strategies)
