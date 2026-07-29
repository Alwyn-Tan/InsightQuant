"""Backtest metrics - risk calculations."""

import numpy as np
import pandas as pd


def calculate_max_drawdown(portfolio_value: pd.Series) -> tuple[float, pd.Timestamp, pd.Timestamp]:
    """
    Calculate maximum drawdown.

    Returns
    --------
    tuple
        (max_drawdown, peak_date, trough_date)
    """
    cumulative = (1 + portfolio_value.pct_change().dropna()).cumprod()
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max

    max_dd = drawdown.min()
    trough_idx = drawdown.idxmin()
    peak_idx = cumulative.loc[:trough_idx].idxmax()

    return max_dd, peak_idx, trough_idx


def calculate_drawdown_series(portfolio_value: pd.Series) -> pd.Series:
    """Calculate drawdown series."""
    cumulative = (1 + portfolio_value.pct_change().dropna()).cumprod()
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max
    return drawdown


def calculate_var(
    returns: pd.Series,
    confidence: float = 0.05,
    method: str = "historical",
) -> float:
    """
    Calculate Value at Risk.

    Parameters
    ----------
    returns : pd.Series
        Daily returns.
    confidence : float
        Confidence level (e.g., 0.05 for 95% VaR).
    method : str
        "historical" or "parametric".
    """
    if method == "historical":
        return np.percentile(returns.dropna(), confidence * 100)
    elif method == "parametric":
        mean = returns.mean()
        std = returns.std()
        return mean - std * np.abs(
            np.percentile(np.random.standard_normal(10000), confidence * 100)
        )
    else:
        raise ValueError(f"Unknown VaR method: {method}")


def calculate_cvar(returns: pd.Series, confidence: float = 0.05) -> float:
    """Calculate Conditional Value at Risk (Expected Shortfall)."""
    var = calculate_var(returns, confidence)
    return returns[returns <= var].mean()


def calculate_beta(returns: pd.Series, market_returns: pd.Series) -> float:
    """Calculate beta relative to market."""
    covariance = returns.cov(market_returns)
    market_variance = market_returns.var()
    if market_variance == 0:
        return 0.0
    return covariance / market_variance


def calculate_alpha(
    returns: pd.Series,
    market_returns: pd.Series,
    risk_free_rate: float = 0.02,
    periods_per_year: int = 252,
) -> float:
    """Calculate Jensen's alpha."""
    beta = calculate_beta(returns, market_returns)
    return (
        returns.mean() * periods_per_year
        - risk_free_rate
        - beta * (market_returns.mean() * periods_per_year - risk_free_rate)
    )


def calculate_tail_ratio(returns: pd.Series) -> float:
    """Calculate tail ratio (95th percentile / 5th percentile)."""
    non_null_returns = returns.dropna()
    if non_null_returns.empty:
        return np.nan
    lower_tail = np.percentile(non_null_returns, 5)
    if np.isclose(lower_tail, 0.0):
        return np.nan
    return np.percentile(non_null_returns, 95) / abs(lower_tail)


def calculate_skewness(returns: pd.Series) -> float:
    """Calculate return skewness."""
    return returns.skew()


def calculate_kurtosis(returns: pd.Series) -> float:
    """Calculate return kurtosis."""
    return returns.kurtosis()


def calculate_omega_ratio(returns: pd.Series, threshold: float = 0.0) -> float:
    """Calculate Omega ratio."""
    excess = returns - threshold
    positive = excess[excess > 0].sum()
    negative = abs(excess[excess < 0].sum())
    if negative == 0:
        return np.inf
    return positive / negative
