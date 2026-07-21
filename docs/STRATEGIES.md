# Strategy Implementation Guide

This document catalogs existing strategies and provides a guide for implementing new ones.

---

## Table of Contents

1. [Strategy Overview](#strategy-overview)
2. [Strategy Catalog](#strategy-catalog)
3. [Implementing a New Strategy](#implementing-a-new-strategy)
4. [Constraint System](#constraint-system)
5. [Rebalancing Logic](#rebalancing-logic)
6. [Best Practices](#best-practices)

---

## Strategy Overview

### What is a Strategy?

A **strategy** is a portfolio construction algorithm. It consumes factor signals and produces target portfolio weights subject to constraints.

Mathematically:

```
strategy: (factor_signals, current_weights, constraints) → target_weights
```

Where:
- **factor_signals**: Dictionary of factor_name → factor values for current date
- **current_weights**: Current portfolio weights
- **constraints**: Position limits, sector limits, turnover budget
- **target_weights**: Desired portfolio weights (sum to ~1.0)

### Key Properties

| Property | Description | Why It Matters |
|----------|-------------|----------------|
| **Rebalancing frequency** | How often weights are updated | Determines trading activity |
| **Turnover budget** | Maximum annual turnover | Controls transaction costs |
| **Position limits** | Max weight per asset / sector | Risk management |
| **Long-only vs. long/short** | Can weights be negative? | Determines strategy type |
| **Factor exposure** | Target factor tilts | Defines the strategy's edge |

### Strategy Categories

```
strategies/
├── single_factor/           # Pure factor tilts
│   ├── momentum_tilt.py     # Long momentum, short anti-momentum
│   └── value_tilt.py        # Long value, short growth
├── multi_factor/            # Composite signals
│   ├── equal_weight.py      # Equal-weighted factor combination
│   └── risk_parity.py       # Risk-adjusted weighting
└── tactical/                # Regime-dependent
    └── defensive_rotation.py  # Defensive positioning in stress
```

---

## Strategy Catalog

### Single-Factor Strategies

#### Momentum Tilt

**Concept**: Go long high-momentum stocks, short low-momentum stocks (or zero out).

**Implementation**: `strategies/single_factor/momentum_tilt.py`

```python
class MomentumTiltStrategy(Strategy):
    """
    Long-only momentum tilt strategy.
    
    Selects top N stocks by momentum z-score and equal-weights them.
    Remaining cash stays in the benchmark (SPY) or cash.
    
    Parameters
    ----------
    factor : MomentumFactor
        The momentum factor to use.
    max_positions : int
        Number of stocks to hold (default: 50).
    threshold : float
        Minimum z-score to include (default: 0.0, i.e., above average).
    """
    
    def __init__(self,
                 factor: MomentumFactor,
                 max_positions: int = 50,
                 threshold: float = 0.0):
        self.factor = factor
        self.max_positions = max_positions
        self.threshold = threshold
    
    @property
    def name(self) -> str:
        return f"momentum_tilt_{self.max_positions}"
    
    @property
    def rebalancing_frequency(self) -> str:
        return "monthly"
    
    @property
    def max_turnover_annual(self) -> float:
        return 3.0  # 300% annual (monthly rebalancing)
    
    @property
    def max_position_size(self) -> float:
        return 0.05  # 5% max per position
    
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        """
        Generate target weights for momentum tilt.
        
        Algorithm:
        1. Get momentum z-scores for this date
        2. Select tickers with z-score > threshold
        3. Take top max_positions by z-score
        4. Equal-weight selected positions
        5. Apply position size constraints
        """
        momentum = factor_exposures.get("momentum")
        if momentum is None:
            raise ValueError("Momentum factor not found in factor_exposures")
        
        # Filter by threshold
        eligible = momentum[momentum > self.threshold]
        
        # Select top N
        selected = eligible.nlargest(self.max_positions)
        
        # Equal weight
        n = len(selected)
        if n == 0:
            return pd.Series(dtype=float)
        
        target = pd.Series(1.0 / n, index=selected.index)
        
        # Apply position limit
        target = target.clip(upper=self.max_position_size)
        
        # Renormalize
        target = target / target.sum()
        
        return target
```

**Variations:**

| Variant | Description | Use Case |
|---------|-------------|----------|
| Long-only | Top N momentum, rest in cash/benchmark | Simple implementation |
| Long/short | Long top N, short bottom N | Market-neutral |
| Sector-neutral | Top N within each sector | Remove sector bias |
| Quality-filtered | Only momentum stocks with quality > median | Avoid junk momentum |

---

#### Value Tilt

**Concept**: Go long cheap stocks (high value z-score), avoid expensive ones.

**Implementation**: `strategies/single_factor/value_tilt.py`

```python
class ValueTiltStrategy(Strategy):
    """
    Long-only value tilt strategy.
    
    Selects top N stocks by composite value z-score.
    """
    
    def __init__(self,
                 factor: ValueFactor,
                 max_positions: int = 50,
                 threshold: float = 0.0):
        self.factor = factor
        self.max_positions = max_positions
        self.threshold = threshold
    
    @property
    def name(self) -> str:
        return f"value_tilt_{self.max_positions}"
    
    @property
    def rebalancing_frequency(self) -> str:
        return "quarterly"  # Value changes slowly
    
    @property
    def max_turnover_annual(self) -> float:
        return 1.0  # 100% annual (quarterly rebalancing)
    
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        value = factor_exposures.get("value")
        if value is None:
            raise ValueError("Value factor not found")
        
        eligible = value[value > self.threshold]
        selected = eligible.nlargest(self.max_positions)
        
        n = len(selected)
        if n == 0:
            return pd.Series(dtype=float)
        
        target = pd.Series(1.0 / n, index=selected.index)
        target = target.clip(upper=self.max_position_size)
        target = target / target.sum()
        
        return target
```

---

### Multi-Factor Strategies

#### Equal-Weight Combination

**Concept**: Combine multiple factors with equal weights, then select top stocks.

**Implementation**: `strategies/multi_factor/equal_weight.py`

```python
class EqualWeightStrategy(Strategy):
    """
    Equal-weighted multi-factor combination.
    
    Combines factor z-scores with equal weights, then selects
    top N stocks by composite score.
    
    Parameters
    ----------
    factors : List[Factor]
        Factors to combine.
    weights : Optional[Dict[str, float]]
        Factor weights (default: equal).
    max_positions : int
        Number of stocks to hold.
    """
    
    def __init__(self,
                 factors: List[Factor],
                 weights: Optional[Dict[str, float]] = None,
                 max_positions: int = 50):
        self.factors = factors
        self.weights = weights or {f.name: 1.0 for f in factors}
        self.max_positions = max_positions
    
    @property
    def name(self) -> str:
        factor_names = "_".join(sorted(self.weights.keys()))
        return f"equal_weight_{factor_names}_{self.max_positions}"
    
    @property
    def rebalancing_frequency(self) -> str:
        return "monthly"
    
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        # Combine factor z-scores
        composite = pd.Series(0.0, index=prices.index.get_level_values("ticker").unique())
        total_weight = sum(self.weights.values())
        
        for factor_name, weight in self.weights.items():
            factor_values = factor_exposures.get(factor_name)
            if factor_values is not None:
                composite += factor_values.reindex(composite.index, fill_value=0) * weight
        
        composite = composite / total_weight
        
        # Select top N
        selected = composite.nlargest(self.max_positions)
        selected = selected[selected > 0]  # Only positive composite scores
        
        n = len(selected)
        if n == 0:
            return pd.Series(dtype=float)
        
        target = pd.Series(1.0 / n, index=selected.index)
        target = target.clip(upper=self.max_position_size)
        target = target / target.sum()
        
        return target
```

---

#### Risk Parity

**Concept**: Allocate weights inversely proportional to asset volatility.

**Implementation**: `strategies/multi_factor/risk_parity.py`

```python
class RiskParityStrategy(Strategy):
    """
    Risk parity weighting.
    
    Weights are inversely proportional to realized volatility.
    Higher volatility → lower weight.
    """
    
    def __init__(self,
                 vol_lookback: int = 63,
                 max_positions: int = 100):
        self.vol_lookback = vol_lookback
        self.max_positions = max_positions
    
    @property
    def name(self) -> str:
        return f"risk_parity_{self.vol_lookback}"
    
    @property
    def rebalancing_frequency(self) -> str:
        return "monthly"
    
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        # Compute realized volatility
        close = prices["close"].unstack(level="ticker")
        returns = close.pct_change()
        vol = returns.rolling(self.vol_lookback).std() * np.sqrt(252)
        
        current_vol = vol.loc[date]
        
        # Inverse volatility weighting
        inv_vol = 1.0 / current_vol
        inv_vol = inv_vol.replace([np.inf, -np.inf], np.nan)
        
        # Select top N by inverse vol (most stable)
        selected = inv_vol.nlargest(self.max_positions)
        selected = selected.dropna()
        
        # Normalize
        target = selected / selected.sum()
        target = target.clip(upper=self.max_position_size)
        target = target / target.sum()
        
        return target
```

---

### Tactical Strategies

#### Defensive Rotation

**Concept**: Rotate to defensive assets (low volatility, quality) when market stress is detected.

**Implementation**: `strategies/tactical/defensive_rotation.py`

```python
class DefensiveRotationStrategy(Strategy):
    """
    Tactical defensive rotation.
    
    In normal markets: hold multi-factor portfolio.
    In high-volatility regimes: rotate to minimum volatility.
    
    Parameters
    ----------
    base_strategy : Strategy
        Strategy to use in normal regimes.
    defensive_strategy : Strategy
        Strategy to use in defensive regimes.
    regime_factor : RegimeFactor
        Factor that detects market regime.
    vol_threshold : float
        VIX level or realized vol threshold for defensive mode.
    """
    
    def __init__(self,
                 base_strategy: Strategy,
                 defensive_strategy: Strategy,
                 regime_factor: RegimeFactor,
                 vol_threshold: float = 0.20):
        self.base_strategy = base_strategy
        self.defensive_strategy = defensive_strategy
        self.regime_factor = regime_factor
        self.vol_threshold = vol_threshold
    
    @property
    def name(self) -> str:
        return "defensive_rotation"
    
    @property
    def rebalancing_frequency(self) -> str:
        return "weekly"  # Check regime weekly
    
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        # Check regime
        regime = factor_exposures.get("regime")
        
        if regime is not None and regime.loc[date] in ["HIGH_VOL", "BEAR_VOLATILE"]:
            # Defensive mode
            return self.defensive_strategy.generate_target_weights(
                date, factor_exposures, current_weights, prices
            )
        else:
            # Normal mode
            return self.base_strategy.generate_target_weights(
                date, factor_exposures, current_weights, prices
            )
```

---

## Implementing a New Strategy

### Step-by-Step Guide

#### 1. Choose the Category

| Question | Category |
|----------|----------|
| Does it tilt toward a single factor? | `single_factor/` |
| Does it combine multiple factors? | `multi_factor/` |
| Does it change based on market conditions? | `tactical/` |

#### 2. Inherit from `Strategy`

```python
from insightquant.strategies.base import Strategy
import pandas as pd
from typing import Dict

class MyNewStrategy(Strategy):
    """
    Brief description of the strategy.
    
    Explain the investment thesis and how it uses factors.
    """
    
    def __init__(self, param1: int = 50, param2: float = 0.5):
        self.param1 = param1
        self.param2 = param2
    
    @property
    def name(self) -> str:
        return f"my_strategy_{self.param1}"
    
    @property
    def rebalancing_frequency(self) -> str:
        return "monthly"  # or "daily", "weekly", "quarterly"
    
    @property
    def max_turnover_annual(self) -> float:
        return 2.0  # 200% annual
    
    @property
    def max_position_size(self) -> float:
        return 0.05  # 5%
    
    @property
    def max_sector_exposure(self) -> float:
        return 0.25  # 25%
    
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        """
        Generate target portfolio weights.
        
        Parameters
        ----------
        date : pd.Timestamp
            Current rebalancing date.
        factor_exposures : dict[str, pd.Series]
            Dictionary of factor_name → factor values for this date.
        current_weights : pd.Series
            Current portfolio weights (index = tickers).
        prices : pd.DataFrame
            Price history up to this date.
        
        Returns
        -------
        pd.Series
            Target weights (index = tickers, values sum to ~1.0).
        """
        # Your implementation here
        pass
```

#### 3. Implement `generate_target_weights()`

**Rules:**
- Weights should sum to approximately 1.0 (or -1.0 to 1.0 for long/short)
- Apply position limits before returning
- Consider turnover relative to current_weights
- Log rationale for weight changes

**Template:**

```python
def generate_target_weights(self,
                            date: pd.Timestamp,
                            factor_exposures: Dict[str, pd.Series],
                            current_weights: pd.Series,
                            prices: pd.DataFrame) -> pd.Series:
    # 1. Get factor signals
    signal = factor_exposures.get("my_factor")
    
    # 2. Convert signals to weights
    # (your algorithm here)
    
    # 3. Apply constraints
    target = target.clip(upper=self.max_position_size)
    
    # 4. Renormalize
    target = target / target.sum()
    
    # 5. Check turnover budget
    turnover = (target - current_weights.reindex(target.index, fill_value=0)).abs().sum() / 2
    if turnover > self.max_turnover_annual / 12:  # Monthly budget
        # Scale down changes
        target = self._limit_turnover(current_weights, target, 
                                      self.max_turnover_annual / 12)
    
    return target
```

#### 4. Add Tests

Create `tests/unit/strategies/test_my_strategy.py`:

```python
import pytest
import pandas as pd
import numpy as np
from insightquant.strategies.single_factor.my_strategy import MyNewStrategy


class TestMyNewStrategy:
    def test_weight_sum(self, synthetic_factors, synthetic_prices):
        """Weights should sum to approximately 1.0."""
        strategy = MyNewStrategy(max_positions=10)
        
        date = pd.Timestamp("2020-06-01")
        weights = strategy.generate_target_weights(
            date=date,
            factor_exposures={"my_factor": synthetic_factors.loc[date]},
            current_weights=pd.Series(dtype=float),
            prices=synthetic_prices
        )
        
        assert abs(weights.sum() - 1.0) < 0.01
    
    def test_position_limits(self, synthetic_factors, synthetic_prices):
        """No position should exceed max_position_size."""
        strategy = MyNewStrategy(max_positions=10)
        
        date = pd.Timestamp("2020-06-01")
        weights = strategy.generate_target_weights(
            date=date,
            factor_exposures={"my_factor": synthetic_factors.loc[date]},
            current_weights=pd.Series(dtype=float),
            prices=synthetic_prices
        )
        
        assert (weights <= strategy.max_position_size + 0.001).all()
    
    def test_turnover_limit(self, synthetic_factors, synthetic_prices):
        """Turnover should not exceed budget."""
        strategy = MyNewStrategy(max_positions=10)
        
        date = pd.Timestamp("2020-06-01")
        current_weights = pd.Series(
            {ticker: 0.1 for ticker in synthetic_factors.loc[date].index[:10]}
        )
        
        weights = strategy.generate_target_weights(
            date=date,
            factor_exposures={"my_factor": synthetic_factors.loc[date]},
            current_weights=current_weights,
            prices=synthetic_prices
        )
        
        turnover = (weights - current_weights.reindex(weights.index, fill_value=0)).abs().sum() / 2
        assert turnover <= strategy.max_turnover_annual / 12 + 0.01
```

#### 5. Register the Strategy

Add to `insightquant/strategies/__init__.py`:

```python
from .single_factor.my_strategy import MyNewStrategy

__all__ = [
    # ... existing strategies
    "MyNewStrategy",
]
```

#### 6. Document

Add to this file (`docs/STRATEGIES.md`) under the appropriate section.

---

## Constraint System

### Built-in Constraints

All strategies inherit these constraints from `Strategy`:

| Constraint | Default | Description |
|------------|---------|-------------|
| `max_position_size` | 0.05 (5%) | Maximum weight for any single position |
| `max_sector_exposure` | 0.25 (25%) | Maximum weight for any sector |
| `max_turnover_annual` | 2.0 (200%) | Maximum annual portfolio turnover |
| `min_positions` | 5 | Minimum number of positions |
| `cash_buffer` | 0.0 (0%) | Minimum cash to hold |

### Applying Constraints

```python
def _apply_constraints(self, target: pd.Series, 
                       sector_map: pd.Series) -> pd.Series:
    """Apply position and sector constraints."""
    
    # Position size limit
    target = target.clip(upper=self.max_position_size)
    
    # Sector limit
    sector_weights = target.groupby(sector_map).sum()
    overweight_sectors = sector_weights[sector_weights > self.max_sector_exposure].index
    
    for sector in overweight_sectors:
        sector_tickers = target[sector_map == sector].index
        sector_total = target[sector_tickers].sum()
        scale = self.max_sector_exposure / sector_total
        target.loc[sector_tickers] *= scale
    
    # Renormalize
    target = target / target.sum()
    
    return target
```

### Custom Constraints

Override in your strategy:

```python
class ConservativeStrategy(Strategy):
    @property
    def max_position_size(self) -> float:
        return 0.03  # 3% instead of 5%
    
    @property
    def max_sector_exposure(self) -> float:
        return 0.15  # 15% instead of 25%
    
    @property
    def max_turnover_annual(self) -> float:
        return 1.0  # 100% instead of 200%
```

---

## Rebalancing Logic

### Rebalancing Dates

The backtest engine determines rebalancing dates based on `rebalancing_frequency`:

| Frequency | Rebalancing Days | Typical Use |
|-----------|-----------------|-------------|
| `daily` | Every trading day | Vol targeting, stop-losses |
| `weekly` | Every Friday (or last trading day of week) | Tactical rotation |
| `monthly` | Last trading day of month | Factor tilts |
| `quarterly` | Last trading day of quarter | Strategic allocation |

### Turnover Budgeting

Annual turnover is distributed across rebalancing periods:

```python
# Monthly rebalancing: budget per month = annual / 12
monthly_budget = strategy.max_turnover_annual / 12

# Quarterly rebalancing: budget per quarter = annual / 4
quarterly_budget = strategy.max_turnover_annual / 4
```

### Turnover Limiting

If the strategy generates too much turnover, scale down changes:

```python
def _limit_turnover(self, 
                    current: pd.Series, 
                    target: pd.Series,
                    budget: float) -> pd.Series:
    """Scale down target weights to meet turnover budget."""
    turnover = (target - current.reindex(target.index, fill_value=0)).abs().sum() / 2
    
    if turnover <= budget:
        return target
    
    # Scale factor: how much we can change
    scale = budget / turnover
    
    # Interpolate between current and target
    limited = current.reindex(target.index, fill_value=0) + scale * (
        target - current.reindex(target.index, fill_value=0)
    )
    
    return limited / limited.sum()
```

---

## Best Practices

### 1. Start Simple

Begin with equal-weighting before adding complexity:

```python
# Simple: equal-weight top N
selected = signal.nlargest(self.max_positions)
target = pd.Series(1.0 / len(selected), index=selected.index)

# Complex: risk-adjusted weighting
# (add this only after simple version works)
```

### 2. Document the Investment Thesis

Every strategy should explain why it should work:

```python
class MomentumTiltStrategy(Strategy):
    """
    Momentum tilt strategy.
    
    Investment thesis: Assets with strong past returns tend to
    continue outperforming due to investor underreaction and
    gradual information diffusion (Jegadeesh & Titman, 1993).
    
    This strategy captures the momentum premium by holding
    a concentrated portfolio of high-momentum stocks.
    
    Risks:
    - Momentum crashes during market reversals (Daniel & Moskowitz, 2016)
    - High turnover increases transaction costs
    - Concentration increases idiosyncratic risk
    """
```

### 3. Test Constraint Handling

Strategies must gracefully handle edge cases:

```python
def test_no_eligible_stocks(self, synthetic_prices):
    """Strategy handles case where no stocks meet criteria."""
    strategy = MyNewStrategy(threshold=999)  # Impossibly high
    
    weights = strategy.generate_target_weights(...)
    
    # Should return empty or all cash, not crash
    assert len(weights) == 0 or weights.sum() == 0
```

### 4. Log Decisions

Strategies should log why weights changed:

```python
def generate_target_weights(self, ...):
    # ... compute weights ...
    
    self.logger.info(
        f"Rebalance on {date}: selected {len(selected)} stocks, "
        f"top factor value: {selected.iloc[0]:.2f}, "
        f"turnover: {turnover:.2%}"
    )
    
    return target
```

### 5. Validate with Backtests

Before using a strategy, run it through the backtest engine:

```python
engine = VectorizedBacktest(
    prices=prices,
    strategy=strategy,
    rebalancing=strategy.rebalancing_frequency,
    transaction_costs=0.001
)
results = engine.run()

# Check metrics
assert results.sharpe_ratio > 0.5
assert results.max_drawdown < 0.30
assert results.annual_turnover < strategy.max_turnover_annual * 1.1
```

---

## References

### Academic Papers

1. Jegadeesh, N., & Titman, S. (1993). "Returns to Buying Winners and Selling Losers." *Journal of Finance*, 48(1), 65-91.

2. Asness, C. S. (1997). "The Interaction of Value and Momentum Strategies." *Financial Analysts Journal*, 53(2), 29-36.

3. Daniel, K., & Moskowitz, T. J. (2016). "Momentum Crashes." *Journal of Financial Economics*, 122(2), 221-247.

4. Qian, E. (2006). "On the Financial Interpretation of Risk Contribution." *Journal of Portfolio Management*, 32(4), 56-64.

### Related Documentation

- [docs/ARCHITECTURE.md](ARCHITECTURE.md) — Design philosophy
- [docs/FACTORS.md](FACTORS.md) — Factor implementation guide
- [docs/DEVELOPMENT.md](DEVELOPMENT.md) — Development workflow
- [docs/COMPLIANCE.md](COMPLIANCE.md) — Compliance design
