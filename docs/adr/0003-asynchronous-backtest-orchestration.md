# ADR 0003: Asynchronous Backtest Orchestration

- Status: Accepted
- Date: 2026-07-22

## Context

Fetching data and running a multi-asset backtest can exceed a web request's practical lifetime. The UI needs a way to submit work, observe progress, and later retrieve a durable result without tying simulation code to HTTP.

## Decision

Use Celery with Redis as the broker and result backend for API-initiated backtests. FastAPI validates and submits a job; a worker loads inputs, instantiates a registered strategy, runs the pure backtest engine, and reports progress. PostgreSQL's `BacktestRun` is the durable record of requested configuration and results.

## Consequences

- Slow work is isolated from web workers.
- Multiple workers can process independent research runs.
- The task result is observable through Celery while a durable record supports auditability and UI history.
- Inputs and results must be JSON-safe at the task boundary.

## Implementation

`POST /backtests` persists the immutable dataset ID, resolved configuration,
provenance, and Celery task ID before it queues work. The worker verifies and
loads only that immutable dataset, updates the durable lifecycle state, stores
checksummed file-backed artifacts, and records structured failures. It never
substitutes synthetic prices for an unavailable dataset.
