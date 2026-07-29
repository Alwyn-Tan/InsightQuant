# ADR 0001: Layered Research Architecture

- Status: Accepted
- Date: 2026-07-22

## Context

Quantitative research changes rapidly: a researcher may replace a factor without changing portfolio construction, swap a data provider without changing a signal, or run the same engine through a notebook and an API. Coupling these concerns makes the system difficult to validate and encourages side effects inside research code.

## Decision

Organize the backend into five layers:

1. **Data** retrieves and normalizes inputs.
2. **Factors** calculate signal panels from those inputs.
3. **Strategies** transform signals and history into target weights.
4. **Backtest** simulates execution and reports a portfolio path.
5. **Application delivery** provides persistence, HTTP endpoints, workers, and UI adapters.

The first four layers must not require FastAPI request objects or database sessions. Registries are the extension point for named factor and strategy implementations. The application layer orchestrates a research run but does not embed the calculations.

## Consequences

- Factor and strategy implementations are easy to test on synthetic panels.
- Direct research code and Celery workers can share one engine.
- The architecture permits changing providers and delivery channels with limited impact.
- Parameters, provenance, and results need an explicit run record at the application boundary.

## Current gaps

The separation exists in package layout and most imports, but strategy implementations sometimes compute factors directly and the current worker does not persist an end-to-end `BacktestRun`. Complete this ADR by introducing an explicit research-run input/output object and a persisted lifecycle.
