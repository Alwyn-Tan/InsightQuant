# InsightQuant

InsightQuant is an early-stage platform for researching systematic investment ideas and simulating how those ideas would have behaved on historical market data. Its Python core loads market data, calculates factor signals, constructs portfolio weights, simulates rebalances, and reports return/risk metrics. FastAPI, Celery, PostgreSQL/TimescaleDB, Redis, and a React dashboard make that core available as a local application.

This is research software, not a live-trading system. It does not send orders to a broker, and a positive backtest is not evidence that a strategy will work in the future.

## In Plain English

~~~text
historical prices
      |
      v
factor: a score for each asset, such as momentum or trend
      |
      v
strategy: rules that turn scores into target portfolio weights
      |
      v
backtest: replay the strategy over past dates with modeled costs
      |
      v
metrics: return, risk, drawdown, and risk-adjusted performance
~~~

For example, a momentum factor scores stocks from past returns. A momentum strategy ranks those scores and allocates to the highest-ranked names. A backtest repeats this decision on a monthly schedule and shows the resulting simulated portfolio path.

## Should You Use It?

InsightQuant is useful if you want to:

- Learn the practical workflow of factor research, portfolio construction, and backtesting.
- Prototype daily-frequency, US-equity-style strategies in Python.
- Explore a small full-stack example of a quant research application.
- Extend immutable data preparation, factors, strategies, reports, or UI views.

It is not ready for live order routing, real capital, production investment decisions, regulatory reporting, or research requiring point-in-time fundamentals, historical index membership, realistic liquidity/capacity, and complete corporate-action treatment.

Read the [implementation guide](docs/implementation.md) before adopting or extending the project. It records the architecture, development workflow, actual behavior, implementation gaps, and remediation priorities.

## Included Capabilities

- Immutable Yahoo Finance OHLCV preparation with raw and normalized artifacts.
- v0.1 price-derived factor registry: momentum and trend only.
- v0.1 strategy registry: equal-weight baseline, monthly momentum rotation, and trend-filtered momentum rotation.
- Daily, weekly, monthly, and quarterly rebalance schedules.
- Percentage transaction costs and fixed-basis-point slippage.
- Portfolio-value, weights, trades, and return/risk metric reports.
- FastAPI endpoints, application-managed schema migration, Celery task queue, and React dashboard.

## Important Limitations

The included functionality is a prototype:

- Fundamental, macro, quality, and regime factors are out of scope until point-in-time source data exists.
- The configured static US ETF Core 10 universe creates survivorship bias in historical tests.
- Signals are generated after the daily close and fill at the next available open. The engine has a fractional-share/cash ledger, but still lacks borrow, financing, taxes, capacity, and complete corporate-action/delisting handling.
- The engine clips negative weights to zero, so nominal long/short strategies execute long-only.
- API-created backtests persist their immutable dataset ID, parameters, task lifecycle, result metadata, and ledger artifacts.
- Sector risk controls, factor neutralization, and authentication are out of scope for v0.1.

Use the repository to learn and prototype. Independently validate any hypothesis with point-in-time data, explicit signal/execution timing, realistic costs, and out-of-sample testing.

## Architecture

~~~text
React UI --> FastAPI API --> PostgreSQL metadata
                 |
                 +--> Redis --> Celery worker --> research engine
                                               |
yfinance --> immutable preparation --> factors --> strategies --> backtest --> metrics
~~~

The engine is deliberately separate from the web application. The Python packages under backend/data, backend/factors, backend/strategies, and backend/backtest can be used from a research script without FastAPI or a database. Backend/app and frontend provide persistence, asynchronous orchestration, and a user interface around the engine.

| Component | Purpose | Location |
| --- | --- | --- |
| Data | Prepare and verify immutable market-data snapshots | backend/data |
| Factors | Calculate asset-level signals | backend/factors |
| Strategies | Convert signals/history into target weights | backend/strategies |
| Backtest | Simulate rebalances, costs, value, and metrics | backend/backtest |
| Application | HTTP API, persistence, and background tasks | backend/app |
| Frontend | Dashboard and research workflow views | frontend/src |

## Run It Locally

### Prerequisites

- Python 3.12
- Node.js 18+ and npm
- PostgreSQL and Redis, or Docker Compose to provide them
- Internet access for Yahoo Finance

Copy .env.example to .env and adjust settings as needed. Defaults expect PostgreSQL at localhost:5433 and Redis at localhost:6379.

### Backend API

~~~bash
cd backend
python -m scripts.migrate_database
python -m scripts.seed_data
uvicorn app.main:app --reload
~~~

### Background Worker

In a second terminal:

~~~bash
cd /path/to/InsightQuant/backend
celery -A app.workers.celery_app worker --loglevel=info
~~~

### Frontend

In a third terminal:

~~~bash
cd frontend
npm ci
npm run dev
~~~

- UI: http://localhost:5173
- API health: http://localhost:8000/api/health
- Development API docs: http://localhost:8000/api/docs

### Docker Compose

~~~bash
docker compose up --build
~~~

The backend and worker containers mount `./backend` at `/app`; configuration and immutable datasets are mounted separately at `/config` and `/data`.

## Direct Python Example

~~~python
from data.service import DataService
from strategies.registry import StrategyRegistry
from backtest.engine import VectorizedBacktest

prices = DataService().load_dataset("us_etf_daily_<dataset-id>")
strategy = StrategyRegistry.get_strategy("momentum_rotation")
results = VectorizedBacktest(
    prices=prices,
    strategy=strategy,
    rebalancing="monthly",
    initial_capital=1_000_000,
).run()

print(results["metrics"])
~~~

Run this from `backend/`. Record the immutable dataset ID, code revision, parameters, rebalance schedule, fees, and slippage with every result.

## Repository Map

~~~text
backend/
  app/           FastAPI routes, database services, Celery tasks
  data/          Immutable market-data preparation and catalog
  factors/       Factor contract, implementations, registry
  strategies/    Strategy contract, implementations, registry
  backtest/      Simulation engine, execution models, metrics
  scripts/       Database setup, migration, and maintenance commands
frontend/        React + TypeScript + Vite client
tests/           Synthetic fixtures and Python/API tests
docs/            Guides, technical audit, and architecture decisions
~~~

## Documentation

- [v0.1 user manual](docs/V0.1_USER_MANUAL.md)
- [v0.1 build status and remaining release gates](docs/V0.1_TODO.md)
- [Implementation guide](docs/implementation.md)
- [Data contract and provenance](docs/DATA.md)
- [Factors](docs/FACTORS.md)
- [Strategies](docs/STRATEGIES.md)
- [Backtesting and metrics](docs/BACKTESTING.md)
- [API and persistence](docs/API.md)
- [Architecture decision records](docs/adr/README.md)

## Test and Build

~~~bash
source ~/.bash_profile
conda activate analyse
pytest

cd frontend
npm run build
~~~

The current tests use synthetic data and mainly verify calculation shapes, registries, and basic API behavior. They do not prove factor efficacy, eliminate look-ahead bias, or establish investability.
