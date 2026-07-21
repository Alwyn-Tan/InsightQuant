"""Factor registry and factory."""

from typing import Dict, Type

from factors.base import Factor
from factors.cross_sectional.momentum import MomentumFactor
from factors.cross_sectional.value import PEFactor, PBFactor, DividendYieldFactor
from factors.cross_sectional.quality import ROEFactor, DebtToEquityFactor, EarningsStabilityFactor
from factors.time_series.trend import TrendFactor, MovingAverageCrossoverFactor
from factors.time_series.mean_reversion import MeanReversionFactor, RSIReversionFactor, BollingerReversionFactor
from factors.meta.regime import VolatilityRegimeFactor, TrendRegimeFactor, MacroRegimeFactor


class FactorRegistry:
    """Registry of all available factors."""

    _factors: Dict[str, Type[Factor]] = {
        # Cross-sectional factors
        "momentum": MomentumFactor,
        "pe_ratio": PEFactor,
        "pb_ratio": PBFactor,
        "dividend_yield": DividendYieldFactor,
        "roe": ROEFactor,
        "debt_to_equity": DebtToEquityFactor,
        "earnings_stability": EarningsStabilityFactor,
        # Time-series factors
        "trend": TrendFactor,
        "ma_crossover": MovingAverageCrossoverFactor,
        "mean_reversion": MeanReversionFactor,
        "rsi_reversion": RSIReversionFactor,
        "bollinger_reversion": BollingerReversionFactor,
        # Meta factors
        "volatility_regime": VolatilityRegimeFactor,
        "trend_regime": TrendRegimeFactor,
        "macro_regime": MacroRegimeFactor,
    }

    @classmethod
    def get_factor(cls, name: str, **kwargs) -> Factor:
        """Get a factor instance by name."""
        if name not in cls._factors:
            raise ValueError(f"Unknown factor: {name}. Available: {list(cls._factors.keys())}")
        return cls._factors[name](**kwargs)

    @classmethod
    def list_factors(cls) -> Dict[str, str]:
        """List all available factor names and descriptions."""
        return {
            name: factor_class.__doc__.strip().split("\n")[0] if factor_class.__doc__ else "No description"
            for name, factor_class in cls._factors.items()
        }

    @classmethod
    def register_factor(cls, name: str, factor_class: Type[Factor]) -> None:
        """Register a new factor."""
        cls._factors[name] = factor_class
