# Factor Implementation Guide

This document catalogs existing factors and provides a guide for implementing new ones.

---

## Table of Contents

1. [Factor Overview](#factor-overview)
2. [Factor Catalog](#factor-catalog)
3. [Implementing a New Factor](#implementing-a-new-factor)
4. [Factor Validation](#factor-validation)
5. [Factor Combination](#factor-combination)
6. [Best Practices](#best-practices)

---

## Factor Overview

### What is a Factor?

A **factor** is a quantitative signal that measures some characteristic of an asset. It transforms raw market data into a standardized score that can be used to rank or select assets.

Mathematically, a factor is a function:

```
factor: (market_data) → signal
```

Where:
- **Input**: Market data (prices, volume, fundamentals) up to time *t*
- **Output**: A scalar value for each asset at time *t* (z-score, rank, or raw value)

### Key Properties

| Property | Description | Why It Matters |
|----------|-------------|----------------|
| **Cross-sectional** | Ranks assets against each other | Identifies relative attractiveness |
| **Time-series** | Timing signal per asset | Identifies entry/exit points |
| **Standardized** | Z-scores or ranks | Enables combination across factors |
| **Look-ahead free** | Uses only data available at time *t* | Prevents impossible backtests |
| **Frequency** | How often it updates | Determines rebalancing schedule |

### Factor Categories

```
factors/
├── cross_sectional/     # Rank assets at each point in time
│   ├── momentum.py      # Past returns predict future returns
│   ├── value.py         # Cheap assets outperform expensive ones
│   └── quality.py       # Profitable, stable companies outperform
├── time_series/         # Per-asset timing signals
│   ├── trend.py         # Follow the trend
│   └── mean_reversion.py # Bet against extremes
└── meta/                # Signals about signals
    └── regime.py        # Detect market regime
```

---

## Factor Catalog

### Cross-Sectional Factors

#### Momentum

**Concept**: Assets with strong past returns tend to continue outperforming (Jegadeesh & Titman, 1993).

**Implementation**: `factors/cross_sectional/momentum.py`

```python
class MomentumFactor(Factor):
    """
    Cross-sectional momentum factor.
    
    Computes the return over a long lookback period excluding
    the most recent short period to avoid short-term reversal.
    
    Default: 12-month minus 1-month return (252 - 21 trading days).
    """
    
    def __init__(self, 
                 lookback_long: int = 252,
                 lookback_short: int = 21,
                 min_observations: int = 50):
        self.lookback_long = lookback_long
        self.lookback_short = lookback_short
        self.min_observations = min_observations
    
    @property
    def name(self) -> str:
        return f"momentum_{self.lookback_long}_{self.lookback_short}"
    
    @property
    def frequency(self) -> str:
        return "monthly"  # Typically updated monthly
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        close = data["close"].unstack(level="ticker")
        
        # Raw momentum
        momentum = (
            close.shift(self.lookback_short) - close.shift(self.lookback_long)
        ) / close.shift(self.lookback_long)
        
        # Require minimum observations
        valid_obs = close.notna().rolling(window=self.lookback_long).sum()
        momentum = momentum.where(valid_obs >= self.min_observations)
        
        # Cross-sectional z-score
        momentum_z = (
            momentum.sub(momentum.mean(axis=1), axis=0)
            .div(momentum.std(axis=1), axis=0)
        )
        
        return momentum_z.stack().to_frame("momentum")
```

**Variations**:

| Variant | Parameters | Use Case |
|-----------|-----------|----------|
| Classic | 252-day / 21-day | Standard equity momentum |
| Short-term | 63-day / 21-day | Faster rebalancing |
| Long-term | 504-day / 21-day | Slower, more stable |
| Earnings-weighted | 252-day / 21-day, weighted by earnings quality | Quality-adjusted momentum |

**Interpretation**:
- Positive z-score → asset has outperformed recently
- Negative z-score → asset has underperformed recently
- Typically goes long top decile, short bottom decile

---

#### Value

**Concept**: Cheap assets (low valuation ratios) tend to outperform expensive ones (Fama-French, 1992).

**Implementation**: `factors/cross_sectional/value.py`

```python
class ValueFactor(Factor):
    """
    Composite value factor combining multiple valuation ratios.
    
    Combines:
    - Price-to-Earnings (P/E)
    - Price-to-Book (P/B)
    - Enterprise Value to EBITDA (EV/EBITDA)
    - Price-to-Sales (P/S)
    
    Each ratio is inverted (E/P, B/P, etc.) so higher = cheaper.
    """
    
    def __init__(self, 
                 ratios: List[str] = None,
                 weights: Optional[Dict[str, float]] = None):
        self.ratios = ratios or ["pe", "pb", "evebitda", "ps"]
        self.weights = weights or {r: 1.0 for r in self.ratios}
    
    @property
    def name(self) -> str:
        return "composite_value"
    
    @property
    def frequency(self) -> str:
        return "quarterly"  # Fundamentals update quarterly
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        # data contains fundamental ratios
        # Invert ratios so higher = cheaper
        inverted = {}
        for ratio in self.ratios:
            inverted[ratio] = 1.0 / data[ratio]
        
        # Z-score each ratio
        z_scores = {}
        for ratio, values in inverted.items():
            z_scores[ratio] = (
                values.sub(values.mean(axis=1), axis=0)
                .div(values.std(axis=1), axis=0)
            )
        
        # Weighted average of z-scores
        composite = sum(
            z_scores[r] * self.weights[r] 
            for r in self.ratios
        ) / sum(self.weights.values())
        
        return composite.stack().to_frame("value")
```

**Variations**:

| Variant | Description |
|-----------|-------------|
| P/E only | Simple earnings yield |
| P/B only | Book-to-market (classic Fama-French) |
| Enterprise value | EV/EBITDA, EV/Sales |
| Sector-neutral | Z-score within sectors, not across universe |

---

#### Quality

**Concept**: High-quality companies (profitable, stable, low leverage) tend to outperform (Novy-Marx, 2013).

**Implementation**: `factors/cross_sectional/quality.py`

```python
class QualityFactor(Factor):
    """
    Composite quality factor.
    
    Combines:
    - Profitability: ROE, ROA, gross margin
    - Earnings stability: Std dev of earnings / mean earnings
    - Leverage: Debt-to-equity (inverted)
    - Earnings growth: Consistency of growth
    """
    
    @property
    def name(self) -> str:
        return "composite_quality"
    
    @property
    def frequency(self) -> str:
        return "quarterly"
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        # Profitability
        roe = data["net_income"] / data["book_value"]
        roa = data["net_income"] / data["total_assets"]
        
        # Earnings stability (lower std = higher quality)
        earnings_std = data["net_income"].rolling(8).std()
        earnings_mean = data["net_income"].rolling(8).mean()
        stability = 1.0 / (earnings_std / earnings_mean.abs())
        
        # Leverage (lower = higher quality)
        leverage = 1.0 / (data["total_debt"] / data["book_value"])
        
        # Combine
        quality = (roe + roa + stability + leverage) / 4
        
        # Z-score
        quality_z = (
            quality.sub(quality.mean(axis=1), axis=0)
            .div(quality.std(axis=1), axis=0)
        )
        
        return quality_z.stack().to_frame("quality")
```

---

### Time-Series Factors

#### Trend

**Concept**: Assets in uptrends tend to continue rising (time-series momentum).

**Implementation**: `factors/time_series/trend.py`

```python
class TrendFactor(Factor):
    """
    Time-series trend factor using moving average crossovers.
    
    Signal: +1 when price > SMA(fast) > SMA(slow)
            -1 when price < SMA(fast) < SMA(slow)
             0 otherwise (transition / no trend)
    """
    
    def __init__(self, fast: int = 50, slow: int = 200):
        self.fast = fast
        self.slow = slow
    
    @property
    def frequency(self) -> str:
        return "daily"
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        close = data["close"].unstack(level="ticker")
        
        sma_fast = close.rolling(self.fast).mean()
        sma_slow = close.rolling(self.slow).mean()
        
        # Bullish: price > fast > slow
        bullish = (close > sma_fast) & (sma_fast > sma_slow)
        # Bearish: price < fast < slow
        bearish = (close < sma_fast) & (sma_fast < sma_slow)
        
        signal = pd.DataFrame(0, index=close.index, columns=close.columns)
        signal[bullish] = 1
        signal[bearish] = -1
        
        return signal.stack().to_frame("trend")
```

---

#### Mean Reversion

**Concept**: Extreme deviations from mean tend to reverse (short-term).

**Implementation**: `factors/time_series/mean_reversion.py`

```python
class MeanReversionFactor(Factor):
    """
    Time-series mean reversion factor using z-scores.
    
    Signal: Negative z-score → likely to revert up (positive signal)
            Positive z-score → likely to revert down (negative signal)
    """
    
    def __init__(self, lookback: int = 20):
        self.lookback = lookback
    
    @property
    def frequency(self) -> str:
        return "daily"
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        close = data["close"].unstack(level="ticker")
        
        # Z-score of returns
        returns = close.pct_change()
        z = (
            returns.sub(returns.rolling(self.lookback).mean(), axis=0)
            .div(returns.rolling(self.lookback).std(), axis=0)
        )
        
        # Invert: extreme negative z → positive signal (reversion up)
        signal = -z
        
        return signal.stack().to_frame("mean_reversion")
```

---

### Meta Factors

#### Regime Detection

**Concept**: Market behavior changes across regimes (bull/bear, high/low volatility). Detecting the regime helps strategies adapt.

**Implementation**: `factors/meta/regime.py`

```python
class RegimeFactor(Factor):
    """
    Market regime detection using volatility and trend.
    
    Regimes:
    - BULL_TREND: Low volatility, positive trend
    - BEAR_TREND: Low volatility, negative trend
    - HIGH_VOL: High volatility (direction unclear)
    - LOW_VOL: Low volatility, no clear trend
    """
    
    def __init__(self,
                 vol_lookback: int = 63,
                 vol_percentile: float = 0.75,
                 trend_lookback: int = 126):
        self.vol_lookback = vol_lookback
        self.vol_percentile = vol_percentile
        self.trend_lookback = trend_lookback
    
    @property
    def frequency(self) -> str:
        return "weekly"
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        # Use market index (e.g., SPY) for regime
        market = data.xs("SPY", level="ticker")["close"]
        
        returns = market.pct_change()
        vol = returns.rolling(self.vol_lookback).std() * np.sqrt(252)
        vol_threshold = vol.quantile(self.vol_percentile)
        
        trend = market.pct_change(self.trend_lookback)
        
        regime = pd.DataFrame(index=market.index, columns=["regime"])
        
        high_vol = vol > vol_threshold
        positive_trend = trend > 0
        
        regime.loc[high_vol & positive_trend, "regime"] = "BULL_VOLATILE"
        regime.loc[high_vol & ~positive_trend, "regime"] = "BEAR_VOLATILE"
        regime.loc[~high_vol & positive_trend, "regime"] = "BULL_TREND"
        regime.loc[~high_vol & ~positive_trend, "regime"] = "BEAR_TREND"
        
        return regime
```

---

## Implementing a New Factor

### Step-by-Step Guide

#### 1. Choose the Category

Decide where your factor belongs:

| Question | Category |
|----------|----------|
| Does it rank assets against each other? | `cross_sectional/` |
| Does it time individual assets? | `time_series/` |
| Does it describe market conditions? | `meta/` |

#### 2. Inherit from `Factor`

```python
from insightquant.factors.base import Factor
import pandas as pd

class MyNewFactor(Factor):
    """
    Brief description of what this factor measures.
    
    Cite academic references if applicable.
    """
    
    def __init__(self, param1: int = 20, param2: float = 0.5):
        self.param1 = param1
        self.param2 = param2
    
    @property
    def name(self) -> str:
        return f"my_factor_{self.param1}_{self.param2}"
    
    @property
    def frequency(self) -> str:
        return "monthly"  # or "daily", "weekly", "quarterly"
    
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Compute factor values.
        
        Parameters
        ----------
        data : pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.
            May also contain fundamental columns if available.
        
        Returns
        -------
        pd.DataFrame
            DataFrame indexed [date, ticker] with a single column
            named after the factor. Values should be z-scored.
        """
        # Your implementation here
        pass
```

#### 3. Implement `compute()`

**Rules:**
- Use only data available at time *t* (no look-ahead)
- Handle missing data explicitly
- Return z-scores by default (mean ≈ 0, std ≈ 1)
- Document the mathematical formula in the docstring

**Template:**

```python
def compute(self, data: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract relevant columns
    close = data["close"].unstack(level="ticker")
    
    # 2. Compute raw signal
    # (your formula here)
    
    # 3. Handle missing data
    signal = signal.where(close.notna())
    
    # 4. Cross-sectional z-score (for cross-sectional factors)
    signal_z = (
        signal.sub(signal.mean(axis=1), axis=0)
        .div(signal.std(axis=1), axis=0)
    )
    
    # 5. Stack back to [date, ticker] format
    return signal_z.stack().to_frame("my_factor")
```

#### 4. Add Tests

Create `tests/unit/factors/test_my_factor.py`:

```python
import pytest
import pandas as pd
import numpy as np
from insightquant.factors.cross_sectional.my_factor import MyNewFactor


class TestMyNewFactor:
    def test_basic_computation(self, synthetic_prices):
        factor = MyNewFactor(param1=10)
        result = factor.compute(synthetic_prices)
        
        assert isinstance(result, pd.DataFrame)
        assert "my_factor" in result.columns
        assert not result.empty
    
    def test_z_score_properties(self, synthetic_prices):
        factor = MyNewFactor()
        result = factor.compute(synthetic_prices)
        
        for date, group in result.groupby(level="date"):
            assert abs(group["my_factor"].mean()) < 0.1
            assert abs(group["my_factor"].std() - 1.0) < 0.1
    
    def test_no_look_ahead_bias(self, synthetic_prices):
        """Critical: factor must not use future data."""
        factor = MyNewFactor()
        
        truncated = synthetic_prices.loc[:"2020-06-15"]
        result_full = factor.compute(synthetic_prices)
        result_truncated = factor.compute(truncated)
        
        common_dates = result_truncated.index.get_level_values("date").unique()
        pd.testing.assert_frame_equal(
            result_full.loc[result_full.index.get_level_values("date").isin(common_dates)],
            result_truncated
        )
```

#### 5. Register the Factor

Add to `insightquant/factors/__init__.py`:

```python
from .cross_sectional.my_factor import MyNewFactor

__all__ = [
    # ... existing factors
    "MyNewFactor",
]
```

#### 6. Document

Add to this file (`docs/FACTORS.md`) under the appropriate section:

```markdown
#### My New Factor

**Concept**: Brief description.

**Implementation**: `factors/cross_sectional/my_factor.py`

```python
class MyNewFactor(Factor):
    ...
```

**Variations**: ...

**Interpretation**: ...
```

---

## Factor Validation

### Information Coefficient (IC)

The IC measures how predictive a factor is:

```
IC = correlation(factor_t, return_t+1)
```

Where:
- `factor_t`: Factor value at time *t*
- `return_t+1`: Asset return from *t* to *t+1*

**Interpretation:**

| IC Range | Interpretation |
|----------|----------------|
| > 0.05 | Strong predictive power |
| 0.02 - 0.05 | Moderate predictive power |
| 0.01 - 0.02 | Weak but potentially usable |
| < 0.01 | Not predictive |

**Implementation:**

```python
from insightquant.factors.validation import compute_ic

ic = compute_ic(factor_values, forward_returns, method="spearman")
print(f"Mean IC: {ic.mean():.4f}")
print(f"IC IR: {ic.mean() / ic.std():.4f}")
```

### Turnover Analysis

Factor turnover measures how much the factor rankings change:

```
turnover_t = mean(|rank_t - rank_t-1|) / N
```

High turnover → high transaction costs. Aim for monthly turnover < 0.3 (30% of positions change each month).

### Decay Analysis

Factor decay measures how quickly predictive power fades:

```python
for horizon in [1, 5, 10, 21, 63]:
    ic = compute_ic(factor_t, return_t+horizon)
    print(f"IC at {horizon} days: {ic.mean():.4f}")
```

Typical pattern: IC is highest at short horizons and decays over time.

### Sector Neutrality

Test if factor has sector bias:

```python
sector_exposure = factor_values.groupby(sector_map).mean()
print("Sector exposure:", sector_exposure)
```

If sector exposure is significant, consider sector-neutralizing the factor.

---

## Factor Combination

### Equal Weight

Simple average of z-scores:

```python
combined = (momentum_z + value_z + quality_z) / 3
```

### IC-Weighted

Weight by historical IC:

```python
weights = {
    "momentum": ic_momentum / sum(ics),
    "value": ic_value / sum(ics),
    "quality": ic_quality / sum(ics),
}
combined = sum(factor_z * weight for factor_z, weight in zip(factors, weights))
```

### Optimization

Use mean-variance optimization on factor portfolios:

```python
from insightquant.strategies.multi_factor.optimizer import FactorOptimizer

optimizer = FactorOptimizer(
    factors=[momentum, value, quality],
    objective="sharpe_ratio",
    constraints={"max_turnover": 1.0}
)
target_weights = optimizer.optimize(date, current_weights)
```

---

## Best Practices

### 1. Always Check for Look-Ahead Bias

The most common mistake in factor research. Ensure your factor only uses data available at the computation date.

**Red flags:**
- Using `.shift(-1)` anywhere in the code
- Using future fundamental data (e.g., Q2 earnings before Q2 ends)
- Using adjusted prices without checking adjustment dates

**Test:**
```python
def test_no_look_ahead_bias(self, synthetic_prices):
    truncated = synthetic_prices.loc[:"2020-06-15"]
    result_full = factor.compute(synthetic_prices)
    result_truncated = factor.compute(truncated)
    
    # Results must match up to truncation point
    assert_frame_equal(result_full.loc[:"2020-06-15"], result_truncated)
```

### 2. Handle Missing Data Explicitly

Never silently drop NaNs. Document your missing data strategy:

```python
# Option 1: Require minimum observations
signal = signal.where(observations >= min_required)

# Option 2: Forward fill (with limit)
signal = signal.fillna(method="ffill", limit=5)

# Option 3: Cross-sectional median imputation
signal = signal.fillna(signal.median(axis=1), axis=0)
```

### 3. Standardize Outputs

Always return z-scores (or ranks) so factors are comparable:

```python
# Z-score
z = (signal - signal.mean()) / signal.std()

# Rank (0-1)
rank = signal.rank(pct=True)
```

### 4. Document Mathematical Assumptions

Every factor should cite its academic basis and document assumptions:

```python
class MomentumFactor(Factor):
    """
    Cross-sectional momentum factor.
    
    Based on Jegadeesh & Titman (1993), "Returns to Buying Winners
    and Selling Losers". Momentum is computed as the return over
    the past 12 months excluding the most recent month.
    
    Assumptions:
    - Returns are computed from adjusted close prices
    - Cross-sectional z-scores are computed within the universe
    - Missing data requires at least 50 observations
    """
```

### 5. Test with Synthetic Data

Before testing with real data, verify the factor behaves correctly on synthetic data with known properties:

```python
# Generate trending prices
trending = generate_trending_prices(trend_strength=0.001)
momentum = MomentumFactor().compute(trending)

# Strong trend → high momentum
assert momentum.loc[momentum.index[-1], "AAPL"] > 1.0
```

---

## References

### Academic Papers

1. Jegadeesh, N., & Titman, S. (1993). "Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency." *Journal of Finance*, 48(1), 65-91.

2. Fama, E. F., & French, K. R. (1992). "The Cross-Section of Expected Stock Returns." *Journal of Finance*, 47(2), 427-465.

3. Novy-Marx, R. (2013). "The Other Side of Value: The Gross Profitability Premium." *Journal of Financial Economics*, 108(1), 1-28.

4. Asness, C. S., et al. (2013). "The Devil in HML's Details." *Journal of Portfolio Management*, 39(4), 49-68.

### Related Documentation

- [docs/ARCHITECTURE.md](ARCHITECTURE.md) — Design philosophy
- [docs/STRATEGIES.md](STRATEGIES.md) — Strategy implementation guide
- [docs/DEVELOPMENT.md](DEVELOPMENT.md) — Development workflow
- [docs/COMPLIANCE.md](COMPLIANCE.md) — Compliance design
