# AGENTS.md

This repository is for quantitative research and backtesting.

## Tech stack
- **Language:** Python 3.10+
- **Data Analysis:** pandas, numpy, polars
- **Visualization:** matplotlib, plotly
- **Statistical/ML:** scipy, scikit-learn, statsmodels
- **Data Sources:** yfinance, akshare (A-share), tushare, ccxt (crypto)
- **Backtesting Frameworks:** vectorbt, backtrader, zipline-reloaded, quantconnect-cli

## Project Structure
```
InsightQuant/
├── data/                    # Raw & processed market data
│   ├── raw/
│   ├── processed/
│   └── loaders/             # Data fetching modules
├── factors/                 # Factor mining & research
│   ├── alpha/               # Alpha factor implementations
│   ├── validation/            # Factor IC, turnover, decay analysis
│   └── neutralization/      # Risk factor neutralization
├── strategies/              # Strategy implementations
│   ├── single_factor/       # Single factor strategies
│   ├── multi_factor/        # Multi-factor combination
│   └── event_driven/        # Event-driven strategies
├── backtest/                # Backtesting engine & execution
│   ├── engine/              # Core backtest logic
│   ├── execution/           # Order simulation, slippage, fees
│   └── metrics/             # Performance evaluation (Sharpe, MaxDD, etc.)
├── research/                # Jupyter notebooks, EDA, research reports
├── live_trading/            # Live trading infrastructure (future)
│   ├── connectors/          # Broker/exchange APIs
│   ├── risk/                # Real-time risk management
│   └── monitoring/          # Position & PnL tracking
├── utils/                   # Shared utilities
└── configs/                 # Strategy & environment configs
```

## Primary goals
When making changes, prioritize:
1. **Reproducibility** — All research must be reproducible with fixed seeds and version pins
2. **Statistical rigor** — Avoid overfitting, use proper out-of-sample testing
3. **Modularity** — Factors, strategies, and execution are cleanly separated
4. **Performance** — Vectorized operations preferred; profile before optimizing
5. **Documentation** — Document assumptions, data sources, and methodology

## General working rules
- Read relevant data schemas and factor definitions before implementing
- Follow the existing module structure; don't scatter logic across notebooks
- Prefer pandas/polars DataFrames for tabular data; use numpy for numerical kernels
- Keep backtest logic pure (no side effects during simulation)
- Version-control large datasets with DVC or document download scripts
- Do not hardcode API keys; use environment variables or config files
- Do not commit raw data or large output files to git

## Code quality expectations
- Use type hints for all public functions
- Keep functions focused; a function should do one thing well
- Document mathematical assumptions in docstrings
- Handle missing data explicitly (don't silently drop NaNs)
- Log key decisions and parameter choices

## Testing and validation
- Unit test factor calculations with synthetic data
- Validate backtest results against known benchmarks
- Run walk-forward analysis before claiming strategy viability
- Report Sharpe ratio, max drawdown, and turnover in strategy summaries

## Response expectations
When finishing a task:
- Summarize what was implemented and why
- List files touched and any new dependencies
- Note any assumptions about data frequency or market regime
- Flag if results are in-sample only or require further validation
