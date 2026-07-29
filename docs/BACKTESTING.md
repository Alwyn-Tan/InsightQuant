# Backtesting and Metrics

## Engine lifecycle

`VectorizedBacktest` receives canonical daily OHLCV bars, a `Strategy`, a rebalance frequency, starting capital, and an optional benchmark return series. It applies the fixed v0.1 execution assumptions: percentage transaction costs and five basis points of slippage. Its `run()` method:

1. Validates complete `open` and `close` values for every instrument and session.
2. Selects daily, Friday-weekly, month-end, or quarter-end decision dates from observed sessions.
3. Values holdings and cash at each completed close.
4. Generates a target using only close history through that session.
5. Records an order after the close for the next available daily open, then
   fills it with fractional shares, slippage, fees, and an explicit cash
   balance. A final-session order without a following open is recorded as a
   `NO_NEXT_AVAILABLE_OPEN` rejection.
6. Reconciles final cash plus marked holdings to the final portfolio value using
   an absolute/relative tolerance.
7. Records the named factor outputs and target weights used at each decision.
8. Returns `portfolio_value`, `cash`, daily `weights`, `holdings`, `orders`,
   `rejected_orders`, `fills` (also exposed as `trades`), `factor_values`,
   `target_weights`, timing metadata, reconciliation, and metrics.

The calculation operates at daily close frequency and assumes `252` periods per year. Strategy-generated weights are currently re-clipped to non-negative values by the engine, even when a strategy generates a market-neutral long/short portfolio.

## Execution assumptions

| Component | Implemented behavior | Important limitation |
| --- | --- | --- |
| Signal and execution timing | Signal, decision, and order occur after a completed daily close; execution is at the next available daily open | Intraday timing, auction mechanics, and order queue position are not modeled |
| Fixed slippage | Buy/sell price is shifted by configured basis points from the next open | Simplified execution price model, not venue-specific market impact |
| Fees | A configured percentage of executed notional reduces cash at fill time; an otherwise unaffordable target is scaled down to avoid invented debt | No taxes, financing, borrow costs, or broker commission schedule |
| Holdings and cash | Fractional shares, explicit cash ledger, end-of-day close marking, and final cash/share reconciliation | No margin, short borrowing, corporate actions, or delisting workflow |
| Constraints | Long-only and per-position clipping; unused allocation remains cash; annual turnover is converted to a per-rebalance limit after initial deployment | No sector map or constraint solver |

Every result is labelled `RESEARCH_ESTIMATE`. Treat it as exploratory and in-sample unless separately evaluated. A production-grade implementation still needs participation limits, financing and borrow costs, corporate actions, delisting treatment, tax handling, and a tested constraint solver.

## Durable Research Runs

Creating a backtest through `POST /api/backtests` requires a `strategy_id`, an immutable `dataset_id`, and optional parameters. The application verifies the dataset manifest before it creates a `BacktestRun`, assigns a Celery task ID, and queues the worker.

The worker records `pending`, `queued`, `running`, `completed`, or `failed`
status on that run. It stores a resolved parameter snapshot and deterministic
configuration checksum, plus dataset artifact checksums, strategy definition,
and submission/worker runtime provenance. Result metadata includes metrics,
timing, coverage, and output label; equity, cash, orders, and fills are stored
as durable ledger artifacts. A failed run retains readable error text and a
machine-readable code, pipeline stage, UTC timestamp, and causal exception
details.

Run summaries deliberately exclude the high-volume ledger payloads. Retrieve the
artifact inventory first, then request the required equity, cash, holdings,
orders, rejected orders, fills, factor values, target weights, or pre/post-trade
constraint artifact
individually.

## Run Retention and Storage

Each run keeps compact PostgreSQL metadata: immutable dataset ID, resolved
configuration checksum, provenance, status, metrics, and failure summary. New
large artifacts are written once beneath `INSIGHTQUANT_DATA_ROOT/runs/<run-id>/`
as checksummed JSON files; PostgreSQL stores only their path, checksum, size,
count, and media type. This prevents routine research runs from duplicating
large time-series payloads in the database.

The v0.1 retention policy is to retain full artifacts only for research evidence
the user explicitly keeps, while exploratory and failed runs may later have
their artifacts purged after the documented retention period. Pin/archive and
purge controls remain saved-run workbench work; until then, local artifacts are
retained.

## Metrics

`generate_metrics_report()` reports total, cumulative, and annualized return; volatility; maximum drawdown; historical VaR/CVaR; Sharpe, Sortino, Calmar, Omega, and tail ratios; and distribution statistics. With a benchmark, it adds benchmark return, beta, Jensen alpha, information ratio, and tracking error.

Risk-free rate defaults to 2% annually. VaR and CVaR use a 5% left-tail threshold by default. The parametric VaR implementation draws random normals without a fixed seed, so it is not deterministic; the report currently uses historical VaR.

Metrics summarize the simulated series. They are not validation: inspect turnover, exposure, capacity, selection bias, data quality, and out-of-sample stability separately.

## Minimal direct usage

```python
from data.service import DataService
from strategies.registry import StrategyRegistry
from backtest.engine import VectorizedBacktest

prices = DataService().load_dataset("us_etf_daily_<dataset-id>")
strategy = StrategyRegistry.get_strategy("momentum_rotation")
results = VectorizedBacktest(prices, strategy, rebalancing="monthly").run()
print(results["metrics"])
```

Run this from `backend/` with `python -m ...` imports available. Record the immutable `dataset_id` and all parameter values alongside metrics before comparing strategies.
