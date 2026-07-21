"""Backtest metrics - reporting and aggregation."""

from typing import Dict, Any
import pandas as pd
import numpy as np

from backtest.metrics.returns import (
    calculate_returns,
    calculate_cumulative_returns,
    calculate_annualized_return,
    calculate_volatility,
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    calculate_calmar_ratio,
    calculate_information_ratio,
)
from backtest.metrics.risk import (
    calculate_max_drawdown,
    calculate_drawdown_series,
    calculate_var,
    calculate_cvar,
    calculate_beta,
    calculate_alpha,
    calculate_tail_ratio,
    calculate_skewness,
    calculate_kurtosis,
    calculate_omega_ratio,
)


def generate_metrics_report(
    portfolio_value: pd.Series,
    benchmark_value: pd.Series = None,
    risk_free_rate: float = 0.02,
    periods_per_year: int = 252,
) -> Dict[str, Any]:
    """
    Generate comprehensive metrics report.

    Parameters
    ----------
    portfolio_value : pd.Series
        Portfolio value over time.
    benchmark_value : pd.Series, optional
        Benchmark portfolio value over time.
    risk_free_rate : float
        Annual risk-free rate.
    periods_per_year : int
        Number of trading periods per year.

    Returns
    --------
    dict
        Dictionary with all performance metrics.
    """
    returns = calculate_returns(portfolio_value)

    if len(returns) == 0:
        return {"error": "No returns data available"}

    # Basic metrics
    total_return = (portfolio_value.iloc[-1] / portfolio_value.iloc[0]) - 1
    annualized_return = calculate_annualized_return(returns, periods_per_year)
    volatility = calculate_volatility(returns, periods_per_year)

    # Risk metrics
    max_dd, peak_date, trough_date = calculate_max_drawdown(portfolio_value)
    var_95 = calculate_var(returns, confidence=0.05)
    cvar_95 = calculate_cvar(returns, confidence=0.05)

    # Ratios
    sharpe = calculate_sharpe_ratio(returns, risk_free_rate, periods_per_year)
    sortino = calculate_sortino_ratio(returns, risk_free_rate, periods_per_year)
    calmar = calculate_calmar_ratio(returns, max_dd, periods_per_year)

    # Return statistics
    win_rate = (returns > 0).mean()
    avg_win = returns[returns > 0].mean()
    avg_loss = returns[returns < 0].mean()
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else np.inf

    report = {
        # Returns
        "total_return": round(total_return, 4),
        "annualized_return": round(annualized_return, 4),
        "cumulative_return": round(calculate_cumulative_returns(returns).iloc[-1], 4),

        # Risk
        "volatility": round(volatility, 4),
        "max_drawdown": round(max_dd, 4),
        "max_drawdown_peak_date": str(peak_date) if pd.notna(peak_date) else None,
        "max_drawdown_trough_date": str(trough_date) if pd.notna(trough_date) else None,
        "var_95": round(var_95, 6),
        "cvar_95": round(cvar_95, 6),

        # Ratios
        "sharpe_ratio": round(sharpe, 4),
        "sortino_ratio": round(sortino, 4),
        "calmar_ratio": round(calmar, 4),

        # Statistics
        "win_rate": round(win_rate, 4),
        "avg_win": round(avg_win, 6),
        "avg_loss": round(avg_loss, 6),
        "profit_factor": round(profit_factor, 4),
        "skewness": round(calculate_skewness(returns), 4),
        "kurtosis": round(calculate_kurtosis(returns), 4),
        "tail_ratio": round(calculate_tail_ratio(returns), 4),
        "omega_ratio": round(calculate_omega_ratio(returns), 4),

        # Period info
        "start_date": str(portfolio_value.index[0]),
        "end_date": str(portfolio_value.index[-1]),
        "num_periods": len(returns),
        "periods_per_year": periods_per_year,
    }

    # Benchmark-relative metrics
    if benchmark_value is not None:
        benchmark_returns = calculate_returns(benchmark_value)
        if len(benchmark_returns) > 0:
            report["benchmark_return"] = round(
                (benchmark_value.iloc[-1] / benchmark_value.iloc[0]) - 1, 4
            )
            report["beta"] = round(calculate_beta(returns, benchmark_returns), 4)
            report["alpha"] = round(
                calculate_alpha(returns, benchmark_returns, risk_free_rate, periods_per_year), 6
            )
            report["information_ratio"] = round(
                calculate_information_ratio(returns, benchmark_returns, periods_per_year), 4
            )
            report["tracking_error"] = round(
                (returns - benchmark_returns).std() * np.sqrt(periods_per_year), 4
            )

    return report


def generate_monthly_returns_table(returns: pd.Series) -> Dict[str, list]:
    """Generate monthly returns table for reporting."""
    monthly = returns.resample("ME").apply(lambda x: (1 + x).prod() - 1)
    monthly_table = {}
    for year in monthly.index.year.unique():
        year_data = monthly[monthly.index.year == year]
        monthly_table[str(year)] = [
            round(year_data[year_data.index.month == m].iloc[0], 4)
            if len(year_data[year_data.index.month == m]) > 0 else None
            for m in range(1, 13)
        ]
    return monthly_table


def generate_rolling_metrics(
    portfolio_value: pd.Series,
    window: int = 63,
    risk_free_rate: float = 0.02,
    periods_per_year: int = 252,
) -> pd.DataFrame:
    """Generate rolling performance metrics."""
    returns = calculate_returns(portfolio_value)

    rolling_sharpe = (
        (returns - risk_free_rate / periods_per_year)
        .rolling(window=window)
        .mean()
        * periods_per_year
        / (returns.rolling(window=window).std() * np.sqrt(periods_per_year))
    )

    rolling_vol = returns.rolling(window=window).std() * np.sqrt(periods_per_year)

    rolling_return = (
        returns.rolling(window=window).apply(lambda x: (1 + x).prod() - 1, raw=True)
        * (periods_per_year / window)
    )

    return pd.DataFrame({
        "rolling_return": rolling_return,
        "rolling_volatility": rolling_vol,
        "rolling_sharpe": rolling_sharpe,
    })
