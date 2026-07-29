# Architecture Decision Records

ADRs capture durable technical choices, their trade-offs, and the work still required to make them complete. They describe the preferred direction; they do not claim that every decision is fully implemented.

| ADR | Status | Decision |
| --- | --- | --- |
| [0001](0001-layered-research-architecture.md) | Accepted | Separate data, factors, strategies, backtesting, and application delivery |
| [0002](0002-canonical-market-data-contract.md) | Accepted | Use a normalized pandas OHLCV panel at the research boundary |
| [0003](0003-asynchronous-backtest-orchestration.md) | Accepted | Run API-initiated backtests through Celery and persist their lifecycle |

## Status definitions

- **Proposed**: under discussion and not yet a project constraint.
- **Accepted**: the chosen direction; implementation may still be partial.
- **Superseded**: replaced by a newer ADR.
