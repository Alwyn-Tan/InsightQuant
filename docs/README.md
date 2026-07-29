# InsightQuant Documentation

This documentation describes the repository as implemented, separating current behavior from intended future capabilities.

| Document | Purpose |
| --- | --- |
| [Implementation guide](implementation.md) | Architecture, development workflow, actual behavior, and remediation priorities |
| [v0.1 user manual](V0.1_USER_MANUAL.md) | End-to-end Docker setup, data preparation, UI workflow, reset, and troubleshooting |
| [v0.1 build TODO](V0.1_TODO.md) | Scoped delivery checklist, acceptance gates, and capstone demo for the first release |
| [Data](DATA.md) | OHLCV contract, loader behavior, caching, and data risks |
| [Factors](FACTORS.md) | Factor contract, catalog, and proxy-data caveats |
| [Strategies](STRATEGIES.md) | Portfolio construction contract and registered strategies |
| [Backtesting](BACKTESTING.md) | Simulation lifecycle, execution assumptions, and metrics |
| [API](API.md) | API surface, persistence model, and background execution |
| [Type checking](TYPE_CHECKING.md) | Pyright policy, rollout steps, and third-party typing guidance |
| [ADRs](adr/README.md) | Durable decisions and implementation direction |

## Reading order

For using the running application, start with the v0.1 User Manual. For
implementation details, read the Implementation Guide, then Data and
Backtesting. Factors and Strategies explain research extensions. API is relevant
when working on the web application or asynchronous runs.

## Research status

InsightQuant is a research prototype. No document should be read as evidence of a strategy's investability or as a representation that a control is production-ready. Validate each hypothesis out of sample, use point-in-time data, and independently assess market, liquidity, execution, and operational risk.
