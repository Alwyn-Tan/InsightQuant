# Architecture Design Document

This document explains the design philosophy, component interactions, and key architectural decisions in InsightQuant.

---

## Table of Contents

1. [Design Philosophy](#design-philosophy)
2. [Component Overview](#component-overview)
3. [Data Flow](#data-flow)
4. [Key Abstractions](#key-abstractions)
5. [Design Decisions](#design-decisions)
6. [Extensibility Points](#extensibility-points)

---

## Design Philosophy

### 1. Separation of Concerns

The framework is organized around three independent layers:

```
┌─────────────────────────────────────────────────────────────┐
│                      STRATEGY LAYER                          │
│   "How much to allocate to each asset?"                    │
│   Inputs: factor signals, current positions, constraints     │
│   Output: target portfolio weights                         │
├─────────────────────────────────────────────────────────────┤
│                      FACTOR LAYER                            │
│   "What is the attractiveness of each asset?"                │
│   Inputs: market data (prices, fundamentals)                 │
│   Output: signal values (z-scores, ranks, 0-1)            │
├─────────────────────────────────────────────────────────────┤
│                      DATA LAYER                              │
│   "What is the state of the market?"                         │
│   Inputs: API calls, local files                             │
│   Output: standardized DataFrames                            │
└─────────────────────────────────────────────────────────────┘
```

**Why this matters:** A researcher can develop a new factor without touching strategy code. A PM can test a new weighting scheme without changing the factor. A developer can swap the data source without touching either.

### 2. Reproducibility by Default

Every computation must be reproducible:
- Fixed random seeds where applicable
- Version-pinned dependencies
- Deterministic data loading (same dates → same data)
- Audit logs for every weight change

### 3. Compliance as a Feature

Trading constraints are not afterthoughts:
- Rebalancing frequency is a first-class property
- Turnover budgets are enforced and monitored
- Position limits are checked before weight generation
- All decisions are logged with rationale

---

## Component Overview

### Data Layer

```
data/
├── loaders/
│   ├── base.py              # Abstract DataLoader
│   └── yfinance_loader.py   # yfinance implementation
└── cache.py                 # Parquet-based local cache
```

**Responsibilities:**
- Fetch raw market data from external sources
- Normalize column names and date formats
- Handle corporate actions (splits, dividends)
- Cache data locally to avoid repeated API calls
- Validate data quality (missing values, stale data)

**Interface:**
```python
class DataLoader(ABC):
    @abstractmethod
    def load_universe(self, universe: str, start: Date, end: Date) -> pd.DataFrame:
        """Return OHLCV DataFrame with MultiIndex [date, ticker]."""
        pass
    
    @abstractmethod
    def load_single(self, ticker: str, start: Date, end: Date) -> pd.DataFrame:
        """Return OHLCV DataFrame for a single ticker."""
        pass
```

### Factor Layer

```
factors/
├── base.py                  # Abstract Factor
├── cross_sectional/         # Rank-based factors
│   ├── momentum.py
│   ├── value.py
│   └── quality.py
├── time_series/             # Per-asset timing
│   ├── trend.py
│   └── mean_reversion.py
└── meta/                    # Factor-of-factors
    └── regime.py
```

**Responsibilities:**
- Transform raw data into trading signals
- Handle look-ahead bias (no future data in signal)
- Standardize outputs (z-scores, ranks, or raw values)
- Declare computation frequency (daily, weekly, monthly)
- Support neutralization (remove market/sector exposure)

**Interface:**
```python
class Factor(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable factor name."""
        pass
    
    @property
    @abstractmethod
    def frequency(self) -> str:
        """Computation frequency: daily, weekly, monthly."""
        pass
    
    @abstractmethod
    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Compute factor values from market data.
        
        Parameters
        ----------
        data : pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.
        
        Returns
        -------
        pd.DataFrame
            DataFrame indexed [date, ticker] with factor values.
            Values should be standardized (z-scores preferred).
        """
        pass
    
    def neutralize(self, 
                   factor_values: pd.DataFrame,
                   risk_factors: pd.DataFrame) -> pd.DataFrame:
        """
        Remove exposure to risk factors (market, sector, etc.).
        Default implementation uses cross-sectional regression.
        """
        pass
```

**Factor Categories:**

| Category | Description | Examples |
|----------|-------------|----------|
| **Cross-sectional** | Rank assets against each other at a point in time | Value, momentum, quality |
| **Time-series** | Timing signals per asset | Trend following, mean reversion |
| **Meta** | Signals about signals | Regime detection, factor momentum |

### Strategy Layer

```
strategies/
├── base.py                  # Abstract Strategy
├── single_factor/           # Pure factor tilts
│   ├── momentum_tilt.py
│   └── value_tilt.py
├── multi_factor/            # Composite signals
│   ├── equal_weight.py
│   └── risk_parity.py
└── tactical/                # Regime-dependent
    └── defensive_rotation.py
```

**Responsibilities:**
- Consume factor signals and produce target portfolio weights
- Apply constraints (position limits, sector limits, turnover budgets)
- Handle rebalancing logic (when to trade, not what to trade)
- Log decisions with rationale

**Interface:**
```python
class Strategy(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        pass
    
    @property
    @abstractmethod
    def rebalancing_frequency(self) -> str:
        """slow (monthly), medium (weekly), fast (daily)"""
        pass
    
    @property
    def max_turnover_annual(self) -> float:
        """Maximum annual turnover (e.g., 2.0 = 200%)."""
        return 2.0
    
    @property
    def max_position_size(self) -> float:
        """Maximum weight for any single position."""
        return 0.05  # 5%
    
    @property
    def max_sector_exposure(self) -> float:
        """Maximum weight for any sector."""
        return 0.25  # 25%
    
    @abstractmethod
    def generate_target_weights(self,
                                date: pd.Timestamp,
                                factor_exposures: Dict[str, pd.Series],
                                current_weights: pd.Series,
                                prices: pd.DataFrame) -> pd.Series:
        """
        Generate target portfolio weights for the given date.
        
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
        pass
```

### Backtest Layer

```
backtest/
├── engine.py                # Core backtest logic
├── execution/
│   ├── slippage.py          # Slippage models
│   └── fees.py              # Fee structures
└── metrics/
    ├── returns.py           # Return statistics
    ├── risk.py              # Risk metrics
    └── reporting.py         # Tear sheet generation
```

**Responsibilities:**
- Simulate strategy execution over historical data
- Apply transaction costs and slippage
- Track positions, cash, and portfolio value over time
- Compute performance metrics
- Generate research reports

**Two Engine Types:**

| Engine | Use Case | Speed |
|--------|----------|-------|
| **Vectorized** | Research, factor screening, parameter sweeps | Fast (seconds) |
| **Event-driven** | Execution simulation, market impact modeling | Slower (minutes) |

The default is vectorized. Event-driven is planned for Phase 4.

---

## Data Flow

### Typical Research Workflow

```
1. DATA LOADING
   yfinance_loader.load_universe("SPY", "2020-01-01", "2024-12-31")
   → prices: DataFrame [date, ticker] × [open, high, low, close, volume]

2. FACTOR COMPUTATION
   momentum.compute(prices)
   → momentum_signal: DataFrame [date, ticker] × [momentum]
   
   value.compute(prices_with_fundamentals)
   → value_signal: DataFrame [date, ticker] × [value]

3. STRATEGY ALLOCATION
   strategy.generate_target_weights(date, {"momentum": momentum_signal.loc[date], ...})
   → target_weights: Series [ticker] → weight

4. BACKTEST SIMULATION
   engine.run()
   → portfolio_value: Series [date] → NAV
   → trades: DataFrame [date, ticker] → shares_traded
   → metrics: dict[str, float]

5. ANALYSIS
   results.tear_sheet() → HTML report with returns, drawdowns, factor attribution
```

### Rebalancing Flow

```
For each rebalancing date:
    1. Check if date is a trading day (calendar.is_trading_day(date))
    2. Compute or refresh factor signals
    3. strategy.generate_target_weights(date, signals, current_weights, prices)
    4. Apply constraints (position limits, sector limits)
    5. Compute trades = target_weights - current_weights
    6. Apply transaction costs (fees, slippage)
    7. Update positions and cash
    8. Log: date, old_weights, new_weights, trades, costs, rationale
```

---

## Key Abstractions

### Universe Management

A "universe" is a set of tradeable assets with history:

```python
class Universe:
    """Manages a set of tradeable assets."""
    
    def __init__(self, name: str, tickers: List[str], 
                 metadata: Optional[pd.DataFrame] = None):
        self.name = name  # e.g., "SPY", "QQQ", "IWM"
        self.tickers = tickers
        self.metadata = metadata  # sector, market cap, etc.
    
    def get_tickers(self, date: pd.Timestamp) -> List[str]:
        """Return tickers that were in the universe on this date."""
        pass
    
    def get_sector_map(self, date: pd.Timestamp) -> pd.Series:
        """Return ticker → sector mapping for this date."""
        pass
```

Why this matters: S&P 500 constituents change over time. Using today's constituents for a 2020 backtest introduces survivorship bias. The universe manager tracks historical membership.

### Trading Calendar

```python
class TradingCalendar:
    """NYSE trading calendar with holidays and early closes."""
    
    def is_trading_day(self, date: pd.Timestamp) -> bool:
        pass
    
    def get_next_trading_day(self, date: pd.Timestamp) -> pd.Timestamp:
        pass
    
    def get_rebalancing_dates(self, frequency: str, 
                              start: Date, end: Date) -> List[pd.Timestamp]:
        """
        Return rebalancing dates for a given frequency.
        
        frequency: "daily", "weekly" (Fridays), "monthly" (last trading day),
                   "quarterly" (last trading day of quarter)
        """
        pass
```

### Audit Log

```python
class AuditLog:
    """Structured logging for compliance and reproducibility."""
    
    def log_rebalance(self, 
                      date: pd.Timestamp,
                      old_weights: pd.Series,
                      new_weights: pd.Series,
                      trades: pd.Series,
                      transaction_costs: float,
                      factor_values: Dict[str, pd.Series],
                      rationale: str):
        """
        Log a rebalancing decision with full context.
        
        This creates an immutable record of why the portfolio changed,
        enabling post-hoc analysis and compliance review.
        """
        pass
```

---

## Design Decisions

### Why Vectorized Backtesting as Default?

| Approach | Pros | Cons | When to Use |
|----------|------|------|-------------|
| **Vectorized** | Fast, simple, great for research | Assumes immediate execution, no market impact | Factor screening, parameter optimization |
| **Event-driven** | Realistic execution, handles partial fills | Slower, more complex | Execution research, market impact modeling |

We default to vectorized because most research questions don't need execution realism. When you do, the event-driven engine will be available.

### Why Z-Scores for Factor Outputs?

Factors return z-scores (mean=0, std=1) by default because:
1. **Comparability** — A momentum z-score of +2 means the same thing regardless of market conditions
2. **Combinability** — You can add z-scores from different factors (momentum + value) meaningfully
3. **Stability** — Z-scores are less sensitive to outliers than raw ranks

Alternative: ranks (0-1) for non-parametric robustness.

### Why Rebalancing Tiers?

| Tier | Frequency | Use Case | Compliance Risk |
|------|-----------|----------|-----------------|
| SLOW | Monthly, Quarterly | Strategic allocation, factor tilts | Low |
| MEDIUM | Weekly | Tactical rotation, risk management | Medium |
| FAST | Daily | Vol targeting, stop-losses | Higher — needs documentation |

Strategies declare their tier. The backtest engine can enforce that daily rebalancing strategies include a documented rationale.

### Why Parquet for Cache?

- **Columnar** — Efficient for reading subsets of columns
- **Compressed** — Smaller than CSV
- **Typed** — Preserves dtypes (dates, categories, floats)
- **Standard** — Supported by pandas, polars, duckdb

---

## Extensibility Points

### Adding a New Factor

1. Create a class inheriting from `Factor`
2. Implement `compute()` method
3. Declare `frequency` property
4. Add to `factors/__init__.py`
5. Write tests with synthetic data

See [docs/FACTORS.md](FACTORS.md) for the full guide.

### Adding a New Strategy

1. Create a class inheriting from `Strategy`
2. Implement `generate_target_weights()`
3. Declare `rebalancing_frequency` and constraint properties
4. Add to `strategies/__init__.py`
5. Write backtest validation tests

See [docs/STRATEGIES.md](STRATEGIES.md) for the full guide.

### Adding a New Data Source

1. Create a class inheriting from `DataLoader`
2. Implement `load_universe()` and `load_single()`
3. Handle data normalization (column names, date formats)
4. Add caching support
5. Write integration tests with mocked API responses

### Adding a New Backtest Engine

1. Create a class implementing the `BacktestEngine` protocol
2. Implement `run()` method returning `BacktestResults`
3. Support the same metrics interface
4. Document trade-offs vs. vectorized engine

---

## Future Architecture

### Phase 4: Live Trading

```
live_trading/
├── interfaces/
│   ├── broker.py              # AbstractBroker protocol
│   └── data_feed.py           # AbstractDataFeed protocol
├── paper/                     # Paper trading implementation
└── production/                  # Live broker implementations
    ├── ibkr.py                # Interactive Brokers
    └── alpaca.py              # Alpaca Markets
```

The live trading layer will reuse the same `Strategy` and `Factor` interfaces. Only the data source and execution layer change.

### Phase 5: Web Dashboard

```
dashboard/
├── api/                       # FastAPI backend
└── frontend/                  # React or Streamlit
    ├── portfolio/             # Current positions, PnL
    ├── research/              # Factor performance, backtest results
    └── compliance/            # Audit logs, turnover reports
```

---

## References

- [docs/DEVELOPMENT.md](DEVELOPMENT.md) — Development workflow
- [docs/FACTORS.md](FACTORS.md) — Factor implementation guide
- [docs/STRATEGIES.md](STRATEGIES.md) — Strategy implementation guide
- [docs/COMPLIANCE.md](COMPLIANCE.md) — Compliance design
