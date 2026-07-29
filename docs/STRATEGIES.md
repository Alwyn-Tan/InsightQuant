# Strategies

## Contract

Strategies implement `Strategy` in `backend/strategies/base.py`. `generate_target_weights()` receives a date, optional factor exposures, current weights, and price history, then returns a ticker-indexed target-weight `Series`.

Before each decision, the engine asks the strategy for named factor outputs,
persists them, and passes the same values back through `factor_exposures` for
target construction. The supported v0.1 strategies therefore do not recompute
their signal while constructing a target.

`StrategyRegistry` maps stable names to implementations. Use `StrategyRegistry.get_strategy(name, **parameters)` to construct one.

## Registered strategies

| Key | Frequency | Current portfolio construction |
| --- | --- | --- |
| `equal_weight_baseline` | Monthly | Equal-weight every eligible ETF in the static universe |
| `momentum_rotation` | Monthly | Rank completed 12-month-minus-1-month ETF returns, select the strongest five, and equal-weight them long-only |
| `trend_filtered_momentum_rotation` | Monthly | Apply the same momentum ranking, but select only ETFs whose completed close is above its 200-session average |

The registry and run form expose only these fixed strategies in v0.1. Adding a
strategy requires a code and test change followed by reseeding; there is no
runtime strategy-management API.

## Constraint behavior

The base class declares maximum annual turnover and individual position size.
The engine's `_apply_constraints()` currently:

1. Removes negative weights, preserving a long-only portfolio.
2. Clips individual targets to `max_position_size`.
3. Rescales only targets above 100%; otherwise unallocated capital remains cash.

There is no sector map, turnover calculation/cap, cash target, or
borrow/collateral model. Treat these properties as an interface for future
enforcement, not a full risk-control system.

## Adding a strategy

1. Define a focused class that returns weights aligned to the full tradable universe.
2. Make parameters explicit and ensure empty/insufficient signal cases return a well-defined portfolio.
3. Decide whether the strategy is long-only or long/short; update the engine before relying on short weights.
4. Register the class in `backend/strategies/registry.py`.
5. Add deterministic tests for selection, parameter validation, limits, and no-data behavior.
6. Evaluate with an out-of-sample or walk-forward protocol, reporting Sharpe, maximum drawdown, turnover, exposures, and transaction-cost sensitivity.
