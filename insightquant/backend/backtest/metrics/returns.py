"""Backtest metrics - returns calculations."""

from typing import Dict
import pandas as pd
import numpy as np


def calculate_returns(portfolio_value: pd.Series) -> pd.Series:
    """Calculate daily returns from portfolio value."""
    returns = portfolio_value.pct_change().dropna()
    return returns


def calculate_cumulative_returns(returns: pd.Series) -> pd.Series:
    """Calculate cumulative returns."""
    return (1 + returns).cumprod() - 1


def calculate_annualized_return(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Calculate annualized return."""
    total_return = (1 + returns).prod() - 1
    n_periods = len(returns)
    if n_periods == 0:
        return 0.0
    years = n_periods / periods_per_year
    return (1 + total_return) ** (1 / years) - 1


def calculate_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Calculate annualized volatility."""
    return returns.std() * np.sqrt(periods_per_year)


def calculate_sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.02,
    periods_per_year: int = 252,
) -> float:
    """Calculate Sharpe ratio."""
    excess_returns = returns - risk_free_rate / periods_per_year
    vol = calculate_volatility(returns, periods_per_year)
    if vol == 0:
        return 0.0
    return excess_returns.mean() * periods_per_year / vol


def calculate_sortino_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.02,
    periods_per_year: int = 252,
) -> float:
    """Calculate Sortino ratio (downside deviation only)."""
    excess_returns = returns - risk_free_rate / periods_per_year
    downside_returns = returns[returns < 0]
    downside_dev = downside_returns.std() * np.sqrt(periods_per_year)
    if downside_dev == 0:
        return 0.0
    return excess_returns.mean() * periods_per_year / downside_dev


def calculate_calmar_ratio(
    returns: pd.Series,
    max_drawdown: float,
    periods_per_year: int = 252,
) -> float:
    """Calculate Calmar ratio."""
    if max_drawdown == 0:
        return 0.0
    annual_return = calculate_annualized_return(returns, periods_per_year)
    return annual_return / abs(max_drawdown)


def calculate_information_ratio(
    returns: pd.Series,
    benchmark_returns: pd.Series,
    periods_per_year: int = 252,
) -> float:
    """Calculate Information ratio (alpha / tracking error)."""
    active_returns = returns - benchmark_returns
    tracking_error = active_returns.std() * np.sqrt(periods_per_year)
    if tracking_error == 0:
        return 0.0
    return active_returns.mean() * periods_per_year / tracking_error
