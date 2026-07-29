# API, Persistence, and Background Work

## Service shape

The FastAPI application is defined in `backend/app/main.py`. Development documentation is available at `/api/docs`; `/api/health` reports the service version and health status. Application routes use the `/api` prefix.

| Area | Routes | Current purpose |
| --- | --- | --- |
| Factors | `/factors` | List the fixed seeded v0.1 factor catalog |
| Strategies | `/strategies` | List the fixed seeded v0.1 strategy catalog |
| Backtests | `/backtests`, `/backtests/{id}`, `/backtests/{id}/artifacts`, `/backtests/{id}/artifacts/{name}` | Submit immutable-dataset runs, reopen summaries (including status and metrics), and retrieve artifacts on demand |
| Data | `/data/datasets`, `/data/datasets/{dataset_id}/instruments/{instrument_id}` | List verified immutable snapshots and read bounded canonical bars for an instrument |

v0.1 is a single-user local workbench. It has no authentication or user
ownership model; do not expose it to an untrusted network.

## Database model

PostgreSQL stores metadata rather than research panels:

- `Factor` and `Strategy` hold user-facing descriptions and JSON parameters.
- `BacktestRun` holds a dataset ID, resolved parameters, deterministic
  configuration checksum, status, timestamps, result metadata, ledger
  artifacts, structured failures, provenance, and a Celery ID.

Apply the schema updates with `cd backend && python -m scripts.migrate_database`; seed the fixed
v0.1 factor and strategy catalog with `python -m scripts.seed_data`. The v0.1
API intentionally has no factor or strategy CRUD routes: extending the catalog
is a code and test change, not a runtime metadata edit.

To start a local research database over, stop the API and Celery worker first,
then run `python -m scripts.reset_database --yes` from `backend/`. It deletes
backtests, factors, and strategies, restarts their numeric IDs, and preserves
the schema and migration history. Run `python -m scripts.seed_data` afterward to
restore the v0.1 strategy and factor metadata.

With Docker Compose, stop `backend` and `celery-worker`, then
run `docker compose run --rm backend python -m scripts.reset_database --yes`.
Bring those services back up and run the seed command in the same way if you
want the default metadata again.

## Asynchronous execution

`POST /backtests` requires `strategy_id` and an immutable `dataset_id`; optional
execution parameters are validated and resolved before queueing. It verifies
the dataset manifest, creates a `BacktestRun`, records a canonical configuration
checksum and submission provenance, records a Celery task ID, and queues
`run_backtest_task` through Redis. The worker loads only the verified immutable
dataset, adds worker runtime provenance, then persists lifecycle status, result
metadata, equity/cash ledger, orders, fills, and structured failures in that
record.

Normal backtest list/detail responses exclude artifact payloads. `GET /backtests/{id}/artifacts` reports available artifacts and their counts; `GET /backtests/{id}/artifacts/{name}` returns one of `portfolio_value`, `cash`, `holdings`, `orders`, `rejected_orders`, `fills`, `factor_values`, `target_weights`, or `constraints` only when the client requests it.

Runs store those large artifacts in checksummed files below the configured data
root, while PostgreSQL stores compact artifact references.

`GET /data/datasets` returns the newest verified snapshot for each named dataset
profile. Each item has a human-facing `display_name` (currently **US ETF Core
10**) plus its internal immutable `dataset_id`, which the run form submits
without displaying as the dataset name.

`GET /data/datasets/{dataset_id}/instruments/{instrument_id}?limit=252` reads
between 30 and 1,000 canonical OHLCV bars from that verified immutable snapshot.
It rejects an unknown dataset or instrument rather than substituting provider
data. The Dataset workbench uses this bounded route for its chart and derived
technical summaries.

## API evolution priorities

1. Validate execution and strategy parameters, including date ranges and costs.
2. Add pagination and idempotency to the saved-run workflow.
3. Add identity, authorization, and ownership only when the application is no longer single-user and local-only.
