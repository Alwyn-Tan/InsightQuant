# Development Guide

This document covers development setup, testing, code style, and contribution workflow for InsightQuant.

---

## Table of Contents

1. [Development Setup](#development-setup)
2. [Project Structure](#project-structure)
3. [Code Style](#code-style)
4. [Testing](#testing)
5. [Data Management](#data-management)
6. [Git Workflow](#git-workflow)
7. [Documentation](#documentation)
8. [Common Tasks](#common-tasks)

---

## Development Setup

### Prerequisites

- Python 3.10 or higher
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- Git

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd InsightQuant

# Create virtual environment and install dependencies
uv sync

# Or with pip
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Verify Installation

```bash
# Run tests
pytest

# Check code style
ruff check .

# Run type checking
mypy insightquant/
```

---

## Project Structure

```
InsightQuant/
├── insightquant/              # Main package (all source code)
│   ├── __init__.py
│   ├── data/
│   ├── factors/
│   ├── strategies/
│   ├── backtest/
│   ├── utils/
│   └── configs/
├── docs/                      # Markdown documentation
├── research/                  # Jupyter notebooks (not committed)
├── tests/                     # Test suite
│   ├── conftest.py            # Shared fixtures
│   ├── unit/                  # Unit tests
│   ├── integration/           # Integration tests
│   └── fixtures/              # Synthetic data for tests
├── pyproject.toml             # Project configuration
├── README.md
└── .gitignore
```

**Important conventions:**
- All source code lives in `insightquant/` — no top-level scripts
- Notebooks live in `research/` — they are not committed (see [Data Management](#data-management))
- Tests mirror the source structure: `tests/unit/factors/` tests `insightquant/factors/`
- Configuration is code, not files — use `configs/` for defaults, override in code

---

## Code Style

### General Rules

1. **Type hints everywhere** — All public functions must have type annotations
2. **Docstrings for all public APIs** — Google style docstrings
3. **One function, one job** — Keep functions focused and composable
4. **Explicit is better than implicit** — No silent NaN dropping, no magic defaults
5. **Fail fast** — Validate inputs at function boundaries

### Example

```python
from typing import Dict, List, Optional
import pandas as pd
import numpy as np

def compute_momentum_signal(
    prices: pd.DataFrame,
    lookback_long: int = 252,
    lookback_short: int = 21,
    min_observations: int = 50
) -> pd.DataFrame:
    """
    Compute cross-sectional momentum signal.
    
    Momentum is defined as the return over the long lookback period
    excluding the most recent short period (to avoid short-term reversal).
    
    Parameters
    ----------
    prices : pd.DataFrame
        MultiIndex [date, ticker] with at least a 'close' column.
    lookback_long : int
        Number of trading days for the long lookback (default: 252 ≈ 1 year).
    lookback_short : int
        Number of trading days to exclude from recent history (default: 21 ≈ 1 month).
    min_observations : int
        Minimum non-NaN observations required to compute momentum for a ticker.
    
    Returns
    -------
    pd.DataFrame
        DataFrame indexed [date, ticker] with a single 'momentum' column
        containing z-scored momentum values.
    
    Raises
    ------
    ValueError
        If prices does not contain a 'close' column.
    """
    if "close" not in prices.columns:
        raise ValueError("prices must contain a 'close' column")
    
    if lookback_short >= lookback_long:
        raise ValueError("lookback_short must be less than lookback_long")
    
    # Compute raw momentum: (P[t-21] - P[t-252]) / P[t-252]
    close = prices["close"].unstack(level="ticker")
    
    momentum = (
        close.shift(lookback_short) - close.shift(lookback_long)
    ) / close.shift(lookback_long)
    
    # Require minimum observations
    valid_obs = close.notna().rolling(window=lookback_long).sum()
    momentum = momentum.where(valid_obs >= min_observations)
    
    # Cross-sectional z-score (within each date)
    momentum_z = (
        momentum.sub(momentum.mean(axis=1), axis=0)
        .div(momentum.std(axis=1), axis=0)
    )
    
    return momentum_z.stack().to_frame("momentum")
```

### Imports

Order: stdlib → third-party → local

```python
# Standard library
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import logging

# Third-party
import numpy as np
import pandas as pd
from scipy import stats

# Local
from insightquant.utils.calendar import TradingCalendar
from insightquant.utils.logging import get_logger
```

### Naming Conventions

| Type | Convention | Example |
|------|-----------|---------|
| Classes | PascalCase | `MomentumFactor`, `VectorizedBacktest` |
| Functions | snake_case | `compute_momentum_signal`, `generate_target_weights` |
| Constants | UPPER_SNAKE_CASE | `MAX_POSITION_SIZE`, `DEFAULT_LOOKBACK` |
| Private | leading underscore | `_validate_inputs`, `_compute_raw_signal` |
| Abstract | ABC suffix | `FactorABC`, `StrategyABC` (optional) |

---

## Testing

### Test Structure

```
tests/
├── conftest.py                # Shared fixtures
├── fixtures/                  # Synthetic data
│   ├── synthetic_prices.py    # Generate fake OHLCV
│   └── synthetic_factors.py   # Generate known signals
├── unit/                      # Fast, isolated tests
│   ├── factors/
│   │   └── test_momentum.py
│   ├── strategies/
│   │   └── test_momentum_tilt.py
│   └── utils/
│       └── test_calendar.py
└── integration/               # Slower, multi-component tests
    └── test_backtest_flow.py
```

### Writing Tests

Every factor must have:
1. **Unit tests** with synthetic data (deterministic, fast)
2. **Property tests** (e.g., "z-scores have mean ≈ 0, std ≈ 1")
3. **Edge case tests** (empty data, all NaN, single ticker)

```python
# tests/unit/factors/test_momentum.py
import pytest
import pandas as pd
import numpy as np
from insightquant.factors.cross_sectional.momentum import MomentumFactor


class TestMomentumFactor:
    """Unit tests for MomentumFactor."""
    
    def test_basic_computation(self, synthetic_prices):
        """Momentum factor computes without errors on valid data."""
        factor = MomentumFactor(lookback_long=10, lookback_short=2)
        result = factor.compute(synthetic_prices)
        
        assert isinstance(result, pd.DataFrame)
        assert "momentum" in result.columns
        assert not result.empty
    
    def test_z_score_properties(self, synthetic_prices):
        """Output is properly z-scored within each date."""
        factor = MomentumFactor(lookback_long=10, lookback_short=2)
        result = factor.compute(synthetic_prices)
        
        # For each date, mean ≈ 0 and std ≈ 1
        for date, group in result.groupby(level="date"):
            assert abs(group["momentum"].mean()) < 0.1
            assert abs(group["momentum"].std() - 1.0) < 0.1
    
    def test_look_ahead_bias(self, synthetic_prices):
        """Factor does not use future data."""
        factor = MomentumFactor(lookback_long=10, lookback_short=2)
        
        # Compute on truncated data
        truncated = synthetic_prices.loc[:"2020-06-15"]
        result_full = factor.compute(synthetic_prices)
        result_truncated = factor.compute(truncated)
        
        # Values up to the truncation point should match
        common_dates = result_truncated.index.get_level_values("date").unique()
        pd.testing.assert_frame_equal(
            result_full.loc[result_full.index.get_level_values("date").isin(common_dates)],
            result_truncated
        )
    
    def test_insufficient_data(self):
        """Factor handles insufficient lookback data gracefully."""
        # Create data shorter than lookback
        dates = pd.date_range("2020-01-01", periods=5, freq="B")
        prices = pd.DataFrame(
            {"close": [100.0] * 5},
            index=pd.MultiIndex.from_product([dates, ["AAPL"]], names=["date", "ticker"])
        )
        
        factor = MomentumFactor(lookback_long=10, lookback_short=2)
        result = factor.compute(prices)
        
        # Should return NaN, not crash
        assert result["momentum"].isna().all()
```

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=insightquant --cov-report=html

# Specific module
pytest tests/unit/factors/

# Specific test
pytest tests/unit/factors/test_momentum.py::TestMomentumFactor::test_basic_computation

# Integration tests only
pytest tests/integration/ -v
```

### Test Fixtures

```python
# tests/conftest.py
import pytest
import pandas as pd
import numpy as np


@pytest.fixture
def synthetic_prices() -> pd.DataFrame:
    """Generate synthetic OHLCV data for testing."""
    np.random.seed(42)
    
    dates = pd.date_range("2020-01-01", "2020-12-31", freq="B")
    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]
    
    data = []
    for ticker in tickers:
        # Random walk with drift
        returns = np.random.normal(0.0005, 0.02, len(dates))
        close = 100 * np.exp(np.cumsum(returns))
        
        for i, date in enumerate(dates):
            data.append({
                "date": date,
                "ticker": ticker,
                "open": close[i] * (1 + np.random.normal(0, 0.001)),
                "high": close[i] * (1 + abs(np.random.normal(0, 0.01))),
                "low": close[i] * (1 - abs(np.random.normal(0, 0.01))),
                "close": close[i],
                "volume": np.random.randint(1_000_000, 10_000_000),
            })
    
    df = pd.DataFrame(data)
    df.set_index(["date", "ticker"], inplace=True)
    return df
```

---

## Data Management

### Principles

1. **Never commit raw data** — Use `.gitignore` to exclude `data/raw/`, `data/processed/`
2. **Document data sources** — Every dataset must have a `README.md` in its directory
3. **Version control download scripts** — Commit the code that fetches data, not the data itself
4. **Use DVC for large datasets** (optional) — If datasets exceed 100MB, use DVC or document S3 paths
5. **Synthetic data for tests** — All tests use generated data, never live API calls

### Directory Structure

```
data/                          # Not committed to git
├── raw/                       # Fetched from APIs
│   ├── yfinance/
│   │   └── README.md          # "Downloaded via yfinance, daily OHLCV"
│   └── fred/
│       └── README.md
├── processed/                 # Cleaned, normalized data
│   ├── prices.parquet
│   └── fundamentals.parquet
└── cache/                     # Local parquet cache (auto-managed)
    └── yfinance/
        └── SPY_2020_2024.parquet
```

### Caching

The `DataLoader` base class includes automatic caching:

```python
# Data is cached automatically after first fetch
loader = YFinanceLoader(cache_dir="data/cache")
prices = loader.load_universe("SPY", "2020-01-01", "2024-12-31")
# Second call reads from cache instantly
prices = loader.load_universe("SPY", "2020-01-01", "2024-12-31")
```

Cache invalidation: delete the parquet file or set `force_refresh=True`.

---

## Git Workflow

### Branch Naming

| Prefix | Purpose | Example |
|--------|---------|---------|
| `feature/` | New functionality | `feature/momentum-factor` |
| `bugfix/` | Bug fixes | `bugfix/cache-invalidation` |
| `docs/` | Documentation | `docs/architecture-update` |
| `refactor/` | Code restructuring | `refactor/factor-base-class` |

### Commit Messages

Format: `<type>: <description>`

| Type | Use for |
|------|---------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `test` | Adding or fixing tests |
| `refactor` | Code change that neither fixes nor adds |
| `perf` | Performance improvement |
| `chore` | Maintenance (deps, config) |

Examples:
```
feat: implement cross-sectional momentum factor
fix: handle missing data in z-score computation
docs: add factor implementation guide
test: add property tests for momentum z-scores
```

### Pull Request Template

```markdown
## What
Brief description of the change.

## Why
Motivation and context.

## How
Key implementation decisions.

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing performed

## Checklist
- [ ] Type hints added
- [ ] Docstrings added
- [ ] Tests added for new functionality
- [ ] No breaking changes (or documented)
```

---

## Documentation

### Docstring Style

Use Google-style docstrings with type hints:

```python
def function_name(param1: int, param2: str) -> bool:
    """
    Short description.
    
    Longer description if needed. Explain the algorithm,
    cite references, note assumptions.
    
    Parameters
    ----------
    param1 : int
        Description of param1.
    param2 : str
        Description of param2.
    
    Returns
    -------
    bool
        Description of return value.
    
    Raises
    ------
    ValueError
        When param1 is negative.
    
    Examples
    --------
    >>> function_name(1, "test")
    True
    
    References
    ----------
    [1] Author, Title, Journal, Year.
    """
    pass
```

### Documentation Files

| File | Audience | Update When |
|------|----------|-------------|
| `README.md` | Everyone | Project-level changes |
| `docs/ARCHITECTURE.md` | Developers | Design decisions change |
| `docs/DEVELOPMENT.md` | Contributors | Workflow changes |
| `docs/FACTORS.md` | Researchers | New factor added |
| `docs/STRATEGIES.md` | Researchers | New strategy added |
| `docs/COMPLIANCE.md` | Compliance, PMs | Trading constraints change |
| `docs/API.md` | Developers | Public API changes |

### Generating API Docs

```bash
# Generate from docstrings
pdoc insightquant/ -o docs/api/

# Or with Sphinx
sphinx-build docs/ docs/_build/
```

---

## Common Tasks

### Add a New Dependency

```bash
# Add runtime dependency
uv add pandas numpy

# Add development dependency
uv add --dev pytest mypy ruff

# Update pyproject.toml manually if needed
```

### Update the Cache

```bash
# Clear all cached data
rm -rf data/cache/*

# Or force refresh in code
loader.load_universe("SPY", "2020-01-01", "2024-12-31", force_refresh=True)
```

### Run a Research Notebook

```bash
# Start Jupyter
jupyter lab research/

# Or with papermill for parameterized execution
papermill research/factor_exploration.ipynb research/output.ipynb -p factor_name momentum
```

### Profile Performance

```python
# In a notebook or script
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your slow code here
results = engine.run()

profiler.disable()
stats = pstats.Stats(profiler).sort_stats("cumtime")
stats.print_stats(20)  # Top 20 functions by cumulative time
```

### Debug a Factor

```python
# Load synthetic data with known properties
from tests.fixtures.synthetic_prices import generate_trending_prices

prices = generate_trending_prices(trend_strength=0.001)
factor = MomentumFactor()
signal = factor.compute(prices)

# Verify: strong trend → high momentum signal
assert signal.loc[signal.index[-1], "AAPL"] > 1.5
```

---

## Troubleshooting

### Import Errors

```bash
# Ensure package is installed in editable mode
pip install -e ".[dev]"

# Check Python path
python -c "import sys; print(sys.path)"
```

### Test Failures Due to Stale Cache

```bash
rm -rf data/cache/
pytest
```

### yfinance Rate Limiting

```python
# Add delays between requests
loader = YFinanceLoader(request_delay=1.0)  # 1 second between requests

# Or use cache exclusively after first download
```

---

## References

- [docs/ARCHITECTURE.md](ARCHITECTURE.md) — Design philosophy
- [docs/FACTORS.md](FACTORS.md) — Factor implementation guide
- [docs/STRATEGIES.md](STRATEGIES.md) — Strategy implementation guide
- [docs/COMPLIANCE.md](COMPLIANCE.md) — Compliance design
