"""Factor registry and factory."""

from factors.base import Factor
from factors.cross_sectional.momentum import MomentumFactor
from factors.time_series.trend import TrendFactor


class FactorRegistry:
    """Registry of v0.1-supported price-derived factors only."""

    _factors: dict[str, type[Factor]] = {
        "momentum": MomentumFactor,
        "trend": TrendFactor,
    }

    @classmethod
    def get_factor(cls, name: str, **kwargs) -> Factor:
        """Get a factor instance by name."""
        if name not in cls._factors:
            raise ValueError(f"Unknown factor: {name}. Available: {list(cls._factors.keys())}")
        return cls._factors[name](**kwargs)

    @classmethod
    def is_supported(cls, name: str) -> bool:
        """Return whether a factor belongs to the executable v0.1 catalog."""

        return name in cls._factors

    @classmethod
    def supported_names(cls) -> tuple[str, ...]:
        """Return stable v0.1 factor names for persistence filters."""

        return tuple(cls._factors)
