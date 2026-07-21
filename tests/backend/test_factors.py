"""Tests for factor implementations."""

import pytest
import pandas as pd
import numpy as np

from factors.cross_sectional.momentum import MomentumFactor
from factors.cross_sectional.value import PEFactor, PBFactor, DividendYieldFactor
from factors.cross_sectional.quality import ROEFactor, DebtToEquityFactor, EarningsStabilityFactor
from factors.time_series.trend import TrendFactor, MovingAverageCrossoverFactor
from factors.time_series.mean_reversion import MeanReversionFactor, RSIReversionFactor, BollingerReversionFactor
from factors.meta.regime import VolatilityRegimeFactor, TrendRegimeFactor, MacroRegimeFactor
from factors.registry import FactorRegistry


class TestMomentumFactor:
    """Tests for MomentumFactor."""

    def test_init(self):
        factor = MomentumFactor(lookback_long=252, lookback_short=21)
        assert factor.lookback_long == 252
        assert factor.lookback_short == 21

    def test_name(self):
        factor = MomentumFactor(lookback_long=252, lookback_short=21)
        assert factor.name == "momentum_252_21"

    def test_frequency(self):
        factor = MomentumFactor()
        assert factor.frequency == "monthly"

    def test_compute(self, sample_ohlcv_data):
        factor = MomentumFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "momentum" in result.columns
        assert len(result) > 0

    def test_compute_zscore(self, sample_ohlcv_data):
        factor = MomentumFactor()
        result = factor.compute(sample_ohlcv_data)
        # Z-scores should be centered around 0
        assert abs(result["momentum"].mean()) < 1.0


class TestValueFactors:
    """Tests for value factors."""

    def test_pe_factor(self, sample_ohlcv_data):
        factor = PEFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "pe_ratio" in result.columns

    def test_pb_factor(self, sample_ohlcv_data):
        factor = PBFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "pb_ratio" in result.columns

    def test_dividend_yield_factor(self, sample_ohlcv_data):
        factor = DividendYieldFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "dividend_yield" in result.columns


class TestQualityFactors:
    """Tests for quality factors."""

    def test_roe_factor(self, sample_ohlcv_data):
        factor = ROEFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "roe" in result.columns

    def test_debt_to_equity_factor(self, sample_ohlcv_data):
        factor = DebtToEquityFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "debt_to_equity" in result.columns

    def test_earnings_stability_factor(self, sample_ohlcv_data):
        factor = EarningsStabilityFactor()
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "earnings_stability" in result.columns


class TestTrendFactors:
    """Tests for trend factors."""

    def test_trend_factor(self, sample_ohlcv_data):
        factor = TrendFactor(lookback=63)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "trend_63" in result.columns

    def test_ma_crossover_factor(self, sample_ohlcv_data):
        factor = MovingAverageCrossoverFactor(short_window=20, long_window=50)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "ma_crossover_20_50" in result.columns


class TestMeanReversionFactors:
    """Tests for mean reversion factors."""

    def test_mean_reversion_factor(self, sample_ohlcv_data):
        factor = MeanReversionFactor(lookback=5)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "mean_reversion_5" in result.columns

    def test_rsi_reversion_factor(self, sample_ohlcv_data):
        factor = RSIReversionFactor(lookback=14)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "rsi_reversion_14" in result.columns

    def test_bollinger_reversion_factor(self, sample_ohlcv_data):
        factor = BollingerReversionFactor(lookback=20)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "bollinger_reversion_20" in result.columns


class TestRegimeFactors:
    """Tests for regime factors."""

    def test_volatility_regime_factor(self, sample_ohlcv_data):
        factor = VolatilityRegimeFactor(lookback=63)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "volatility_regime" in result.columns

    def test_trend_regime_factor(self, sample_ohlcv_data):
        factor = TrendRegimeFactor(lookback=126)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "trend_regime" in result.columns

    def test_macro_regime_factor(self, sample_ohlcv_data):
        factor = MacroRegimeFactor(lookback=252)
        result = factor.compute(sample_ohlcv_data)
        assert isinstance(result, pd.DataFrame)
        assert "macro_regime" in result.columns


class TestFactorRegistry:
    """Tests for FactorRegistry."""

    def test_get_factor(self):
        factor = FactorRegistry.get_factor("momentum")
        assert isinstance(factor, MomentumFactor)

    def test_get_factor_invalid(self):
        with pytest.raises(ValueError):
            FactorRegistry.get_factor("invalid_factor")

    def test_list_factors(self):
        factors = FactorRegistry.list_factors()
        assert "momentum" in factors
        assert "pe_ratio" in factors
        assert "roe" in factors
