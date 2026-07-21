"""Tests for backtest engine."""

import pytest
import pandas as pd
import numpy as np

from backtest.engine import VectorizedBacktest
from backtest.execution.slippage import FixedSlippage, VolumeBasedSlippage, NoSlippage
from backtest.execution.fees import FixedFee, PercentageFee, TieredFee
from backtest.metrics.returns import (
    calculate_returns,
    calculate_cumulative_returns,
    calculate_annualized_return,
    calculate_volatility,
    calculate_sharpe_ratio,
)
from backtest.metrics.risk import (
    calculate_max_drawdown,
    calculate_var,
    calculate_cvar,
    calculate_beta,
    calculate_alpha,
)
from backtest.metrics.reporting import generate_metrics_report
from strategies.single_factor.momentum_tilt import MomentumTiltStrategy


class TestVectorizedBacktest:
    """Tests for VectorizedBacktest."""

    def test_init(self, sample_prices):
        strategy = MomentumTiltStrategy()
        backtest = VectorizedBacktest(
            prices=sample_prices,
            strategy=strategy,
            rebalancing="monthly",
        )
        assert backtest.rebalancing == "monthly"
        assert backtest.strategy == strategy

    def test_run(self, sample_prices):
        strategy = MomentumTiltStrategy()
        backtest = VectorizedBacktest(
            prices=sample_prices,
            strategy=strategy,
            rebalancing="monthly",
            initial_capital=1_000_000,
        )
        results = backtest.run()

        assert "portfolio_value" in results
        assert "trades" in results
        assert "metrics" in results
        assert isinstance(results["portfolio_value"], pd.Series)

    def test_run_daily_rebalancing(self, sample_prices):
        strategy = MomentumTiltStrategy()
        backtest = VectorizedBacktest(
            prices=sample_prices,
            strategy=strategy,
            rebalancing="daily",
        )
        results = backtest.run()
        assert "portfolio_value" in results

    def test_run_weekly_rebalancing(self, sample_prices):
        strategy = MomentumTiltStrategy()
        backtest = VectorizedBacktest(
            prices=sample_prices,
            strategy=strategy,
            rebalancing="weekly",
        )
        results = backtest.run()
        assert "portfolio_value" in results


class TestSlippageModels:
    """Tests for slippage models."""

    def test_fixed_slippage(self):
        slippage = FixedSlippage(bps=5.0)
        prices = pd.DataFrame({"close": pd.Series([100.0, 101.0, 102.0])})
        target_weights = pd.Series([0.5, 0.3, 0.2])
        current_weights = pd.Series([0.4, 0.3, 0.3])
        volumes = pd.Series([1_000_000, 1_000_000, 1_000_000])

        result = slippage.apply(prices, target_weights, current_weights, volumes)
        assert isinstance(result, pd.Series)

    def test_volume_based_slippage(self):
        slippage = VolumeBasedSlippage(base_bps=2.0)
        prices = pd.DataFrame({"close": pd.Series([100.0, 101.0, 102.0])})
        target_weights = pd.Series([0.5, 0.3, 0.2])
        current_weights = pd.Series([0.4, 0.3, 0.3])
        volumes = pd.Series([1_000_000, 1_000_000, 1_000_000])

        result = slippage.apply(prices, target_weights, current_weights, volumes)
        assert isinstance(result, pd.Series)

    def test_no_slippage(self):
        slippage = NoSlippage()
        prices = pd.DataFrame({"close": pd.Series([100.0, 101.0, 102.0])})
        target_weights = pd.Series([0.5, 0.3, 0.2])
        current_weights = pd.Series([0.4, 0.3, 0.3])
        volumes = pd.Series([1_000_000, 1_000_000, 1_000_000])

        result = slippage.apply(prices, target_weights, current_weights, volumes)
        assert isinstance(result, pd.Series)


class TestFeeModels:
    """Tests for fee models."""

    def test_fixed_fee(self):
        fee = FixedFee(per_trade=1.0)
        prices = pd.Series([100.0, 101.0, 102.0])
        weight_changes = pd.Series([0.1, 0.05, -0.05])
        portfolio_value = 1_000_000

        result = fee.calculate(prices, weight_changes, portfolio_value)
        assert result > 0

    def test_percentage_fee(self):
        fee = PercentageFee(commission_pct=0.001)
        prices = pd.Series([100.0, 101.0, 102.0])
        weight_changes = pd.Series([0.1, 0.05, -0.05])
        portfolio_value = 1_000_000

        result = fee.calculate(prices, weight_changes, portfolio_value)
        assert result > 0

    def test_tiered_fee(self):
        fee = TieredFee()
        prices = pd.Series([100.0, 101.0, 102.0])
        weight_changes = pd.Series([0.1, 0.05, -0.05])
        portfolio_value = 1_000_000

        result = fee.calculate(prices, weight_changes, portfolio_value)
        assert result > 0


class TestReturnsMetrics:
    """Tests for returns metrics."""

    def test_calculate_returns(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        assert isinstance(returns, pd.Series)
        assert len(returns) == len(sample_prices) - 1

    def test_calculate_cumulative_returns(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        cumulative = calculate_cumulative_returns(returns)
        assert isinstance(cumulative, pd.Series)
        assert len(cumulative) == len(returns)

    def test_calculate_annualized_return(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        annualized = calculate_annualized_return(returns)
        assert isinstance(annualized, float)

    def test_calculate_volatility(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        vol = calculate_volatility(returns)
        assert isinstance(vol, float)
        assert vol > 0

    def test_calculate_sharpe_ratio(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        sharpe = calculate_sharpe_ratio(returns)
        assert isinstance(sharpe, float)


class TestRiskMetrics:
    """Tests for risk metrics."""

    def test_calculate_max_drawdown(self, sample_prices):
        max_dd, peak_date, trough_date = calculate_max_drawdown(sample_prices.iloc[:, 0])
        assert isinstance(max_dd, float)
        assert max_dd <= 0

    def test_calculate_var(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        var = calculate_var(returns, confidence=0.05)
        assert isinstance(var, float)

    def test_calculate_cvar(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        cvar = calculate_cvar(returns, confidence=0.05)
        assert isinstance(cvar, float)

    def test_calculate_beta(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        market_returns = calculate_returns(sample_prices.iloc[:, 1])
        beta = calculate_beta(returns, market_returns)
        assert isinstance(beta, float)

    def test_calculate_alpha(self, sample_prices):
        returns = calculate_returns(sample_prices.iloc[:, 0])
        market_returns = calculate_returns(sample_prices.iloc[:, 1])
        alpha = calculate_alpha(returns, market_returns)
        assert isinstance(alpha, float)


class TestMetricsReporting:
    """Tests for metrics reporting."""

    def test_generate_metrics_report(self, sample_prices):
        report = generate_metrics_report(sample_prices.iloc[:, 0])
        assert "total_return" in report
        assert "sharpe_ratio" in report
        assert "max_drawdown" in report
        assert "volatility" in report

    def test_generate_metrics_report_with_benchmark(self, sample_prices):
        report = generate_metrics_report(
            sample_prices.iloc[:, 0],
            benchmark_value=sample_prices.iloc[:, 1],
        )
        assert "benchmark_return" in report
        assert "beta" in report
        assert "alpha" in report
