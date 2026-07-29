# Technical Guide

## Purpose

This is InsightQuant's single technical reference. It combines the system architecture, development workflow, and source-based implementation audit. It describes the software as it works today, distinguishes intended design from current behavior, and identifies the work required before the platform can support credible research or execution-adjacent use.

This is not a security certification, legal/compliance review, or investment-performance validation.

## System Boundary

InsightQuant is a local, daily-frequency quantitative research application. It has no broker connector, live market-data ingestion, order-management system, position reconciliation, production identity service, or real-money execution path.

The project is organized so research logic can run independently from the web application:

~~~text
React UI --> FastAPI API --> services --> PostgreSQL metadata
                 v
              Redis --> Celery worker --> research engine
                                           |
yfinance --> data --> factors --> strategies --> backtest --> metrics
~~~

The intended boundaries are:

| Layer | Responsibility | Main code |
| --- | --- | --- |
| Data | Fetch, normalize, validate, and catalog market data | backend/data |
| Factors | Convert price inputs into signals | backend/factors |
| Strategies | Convert signals/history into target weights | backend/strategies |
| Backtest | Simulate rebalances, execution costs, and portfolio results | backend/backtest |
| Application | HTTP, persistence, and asynchronous orchestration | backend/app |
| Presentation | Research workflow screens and API clients | frontend/src |

The first four layers should be pure research code: no HTTP request handling, database sessions, or UI dependencies. The application layer is responsible for submitting, persisting, and inspecting research runs.

## Runtime Flows

### Direct research flow

1. `python -m scripts.prepare_data` creates an immutable daily OHLCV snapshot
   from the configured provider request.
2. `DataService.load_dataset(dataset_id)` verifies the snapshot manifest and
   loads its normalized bars.
3. `VectorizedBacktest` invokes a strategy on each rebalance decision date.
4. The engine records next-open orders/fills, cash, holdings, costs, and
   metrics as a `RESEARCH_ESTIMATE`.

### API-initiated flow

1. A React screen calls a FastAPI route under /api.
2. `POST /backtests` creates a durable `BacktestRun` for a verified immutable
   dataset, then submits its ID to Celery through Redis.
3. The worker loads that dataset, instantiates the persisted strategy, and runs
   the research engine.
4. The worker writes status, metadata, artifacts, or error text back to the
   same `BacktestRun` in PostgreSQL.

This flow persists an immutable-dataset `BacktestRun` before queueing. It freezes
execution defaults, records a canonical configuration checksum and provenance,
then the worker records state transitions, runtime provenance, result metadata,
ledger artifacts, and structured failures in PostgreSQL.

## Data Layer

### Canonical contract

The v0.1 engine accepts canonical daily OHLCV bars indexed by `(date, ticker)`
with `open`, `high`, `low`, `close`, and `volume` columns.  Snapshot preparation
stores this data as an immutable normalized artifact; the engine does not accept
a price-only wide panel.

This schema is the critical boundary between vendor-specific loaders and research code. New loaders should normalize their source into this form and explicitly document field adjustments, timezone, and missing-value policy.

### Current implementation

`prepare_data` retrieves the static US ETF universe from its YAML configuration,
preserves raw provider tables, normalizes bars, validates them, and writes a
content-addressed snapshot directory with `manifest.json`, `validation.json`,
raw artifacts, and `bars.parquet`.  The dataset manifest records request
parameters, coverage, validation output, adjustment policy, checksums, and
artifact paths.  `.env` controls the configuration and data roots.

### Weaknesses and boundaries

- Hard-coded contemporary membership introduces survivorship bias in historical tests.
- Yahoo Finance revisions and availability are outside project control.
- Snapshot preparation validates schema, duplicates, date ordering, OHLC ranges,
  missingness, and request coverage.  Boundary-only coverage differences are
  recorded as warnings; missing expected sessions are errors.
- Auto-adjusted data needs a clear policy for prices, volumes, dividends, and splits before results are compared.

## Factor Layer

Factor defines a name, nominal frequency, and `compute(data)`. Implementations
normally unstack closing prices, calculate a rolling signal, and
cross-sectionally z-score values for each date. The v0.1 registry exposes only
the price-derived `momentum` and `trend` factors.

| Family | Implementations | Actual inputs |
| --- | --- | --- |
| Momentum | Momentum | Price history |
| Trend | Linear-regression trend | Price history |

No point-in-time financial statements, publication dates, reporting lags,
sector data, or beta dataset are integrated.

### Current weaknesses

- Frequency is descriptive metadata, not a scheduler.
- Tests verify basic calculation and output shape, but not signal timing, IC, decay, turnover, factor exposure, or economic validity.

## Strategy Layer

Strategy declares a name, rebalance frequency, maximum turnover and position
size, and a `generate_target_weights` method. The v0.1 registry exposes three
price-based implementations.

| Strategy | Actual construction |
| --- | --- |
| equal_weight_baseline | Equal-weights all eligible ETFs in the static universe. |
| momentum_rotation | Selects the strongest five ETFs by completed 12-month-minus-1-month return and equal-weights them long-only. |
| trend_filtered_momentum_rotation | Applies the momentum ranking only to ETFs above their completed 200-session average. |

### Current weaknesses

- The engine persists each strategy's named decision-time factor outputs and
  passes those outputs into target construction.
- Eligibility is based only on the immutable daily bars. Liquidity, sector,
  holding-period, cash-target, and factor-exposure controls are out of scope.

## Backtest and Execution

`VectorizedBacktest` iterates observed daily sessions.  It marks the existing
cash/share portfolio at close, generates a target after the close on scheduled
daily, weekly, monthly, or quarterly decision dates, then fills that target at
the next observed open.  It returns:

~~~python
{
    "portfolio_value": pd.Series,
    "cash": pd.Series,
    "weights": pd.DataFrame,
    "holdings": pd.DataFrame,
    "orders": pd.DataFrame,
    "fills": pd.DataFrame,
    "metrics": dict,
    "timing": dict,
    "output_label": "RESEARCH_ESTIMATE",
}
~~~

Defaults are 1,000,000 initial capital, a 0.1% percentage fee, and five basis points fixed slippage.

### Constraints currently applied

1. Negative target weights are clipped to zero.
2. Each position is capped by `max_position_size`.
3. Targets over 100% in aggregate are rescaled; targets below 100% leave a
   cash residual.

There is no sector map or explicit target-cash model.

### Execution boundaries

- Signals, decisions, and orders use a completed daily close; orders fill at
  the next available daily open. `order_time` is recorded explicitly, and an
  order lacking a following open is stored as a `NO_NEXT_AVAILABLE_OPEN`
  rejection.
- A fractional-share cash/holdings ledger values positions at daily closes and
  applies slippage and fees at fill time. An otherwise unaffordable target is
  scaled down to keep cash non-negative; unallocated capital remains cash.
- Fixed-basis-point slippage has no participation limit or capacity model.
- The final cash/share ledger reconciles to the final close mark within a
  documented tolerance. The engine enforces the strategy's annual turnover
  budget as a per-rebalance limit after initial deployment and persists
  pre/post-trade constraint records. Corporate actions, dividends, borrow,
  financing, tax, settlement, and delisting remain out of scope.

### Metrics

The reporting module calculates total/cumulative/annualized return, volatility,
maximum drawdown, historical VaR/CVaR, Sharpe, Sortino, Calmar, win rate,
profit factor, skewness, kurtosis, tail ratio, and Omega. Benchmark input adds
beta, alpha, information ratio, and tracking error. Defaults assume 252 periods
per year and a 2% annual risk-free rate.

Metrics summarize the simulated series. They do not establish out-of-sample validity, statistical significance, capacity, turnover, exposure, data integrity, or implementability.

## API and Persistence

FastAPI exposes health and factor, strategy, backtest, and data routes under
`/api`. SQLAlchemy persists the fixed factor and strategy catalog plus
durable backtest runs.

The backtest API requires an immutable dataset ID and persists the requested parameters before it queues Celery. The worker loads only that verified dataset and writes its lifecycle status, output metadata, and ledger artifacts to the same `BacktestRun`.

v0.1 has no authentication, multi-user ownership, audit-log, or compliance
features. It is intended for local, single-user operation only.

## Frontend and Operations

The frontend is React 18, TypeScript, and Vite with Ant Design, TanStack Query,
and Axios. It includes the dashboard, factor catalog, dataset explorer,
strategy builder, and backtest results. The strategy form selects a persisted
strategy and verified immutable dataset, surfaces fixed coverage/warnings, and
submits the same durable run contract as the API.

Docker Compose defines PostgreSQL/TimescaleDB, Redis, backend, Celery worker,
and frontend services. Backend source mounts at `./backend:/app`; configuration
and immutable datasets mount separately at `/config` and `/data`.

## Local Development

### Prerequisites

- Python 3.12
- Node.js 18+ and npm
- PostgreSQL and Redis, or Docker Compose
- Internet access for Yahoo Finance

Copy .env.example to .env and adjust connection settings. Defaults expect PostgreSQL at localhost:5433 and Redis at localhost:6379.

### Start the API

~~~bash
source ~/.bash_profile
conda activate analyse
cd backend
python -m scripts.migrate_database
python -m scripts.seed_data
uvicorn app.main:app --reload
~~~

### Start the worker and frontend

In a second terminal:

~~~bash
source ~/.bash_profile
conda activate analyse
cd /path/to/InsightQuant/backend
celery -A app.workers.celery_app worker --loglevel=info
~~~

In a third terminal:

~~~bash
cd frontend
npm ci
npm run dev
~~~

The UI is available on localhost:5173; API health is on localhost:8000/api/health; development API docs are on localhost:8000/api/docs.

### Tests and build

~~~bash
source ~/.bash_profile
conda activate analyse
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -p no:capture -q tests/backend

cd frontend
npm run build
~~~

The test suite uses deterministic synthetic fixtures for pure factor and
backtest behavior, plus contract tests for immutable datasets and run
artifacts. It does not establish point-in-time data quality, strategy efficacy,
capacity, or out-of-sample validity.

## Development Conventions

- Add type hints and clear docstrings to public Python interfaces.
- Keep factor, strategy, and backtest logic free of HTTP/database side effects.
- Handle missing data explicitly; do not silently change a sample by dropping observations.
- Use deterministic fixtures and fixed seeds. Do not use Python process-randomized hash values for research randomness.
- Record market, data, frequency, execution, parameter, and regime assumptions with research results.
- Prefer vectorized pandas/numpy operations for panel computations; profile before optimizing.
- Update this guide and a relevant ADR when changing a durable architectural boundary.

## Reproducibility and Validation

A credible research run should persist, at minimum:

- Provider, data snapshot/version, symbols/universe membership, query dates, adjustments, and timezone.
- Code revision, factor/strategy parameters, signal timestamp, execution timestamp, rebalance schedule, and cost model.
- Random seed and explicit synthetic-data marker where applicable.
- Input data checksum/location, output metrics, positions, trades, warnings, and failures.

v0.1 records immutable dataset identity, configuration, runtime provenance,
result metadata, and execution artifacts. Results remain in-sample research
estimates until they are assessed with point-in-time data and an out-of-sample
or walk-forward protocol.

## Prioritized Remediation

1. Add point-in-time data, historical membership, and a clearly documented
   treatment for corporate actions and delistings.
2. Add walk-forward research, factor IC/decay analysis, and out-of-sample
   reporting before making any strategy claim.
3. Add liquidity, capacity, tax, and richer execution models before relying on
   the estimates for larger portfolios.
4. Add identity, authorization, and audit controls only before exposing the
   application beyond a local single-user environment.

## Architectural Decisions

The [architecture decision records](adr/README.md) capture the intended
direction: isolated research layers, a canonical data contract, and
asynchronous orchestration around a persisted run lifecycle.
