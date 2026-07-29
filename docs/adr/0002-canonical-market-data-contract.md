# ADR 0002: Canonical Market-Data Contract

- Status: Accepted
- Date: 2026-07-22

## Context

Data vendors expose different schemas, timestamps, adjustments, and missing-data conventions. Allowing vendor-specific frames past the loader makes factors and backtests fragile and obscures research assumptions.

## Decision

Normalize multi-asset price data at the data-layer boundary to a pandas `DataFrame` indexed by `(date, ticker)` with `open`, `high`, `low`, `close`, and `volume` columns. Date/ticker levels are the common interface for factors. The backtest engine and existing strategies may convert this contract to a wide close-price panel internally for vectorized calculations.

Each loader owns source-specific column mapping, adjustment policy, and provider behavior. The service owns cache selection. Future provider adapters must preserve the canonical contract and attach provenance sufficient to reproduce the raw query.

## Consequences

- Factor implementations can share a stable input shape.
- Data-source swaps stay localized to loaders.
- Validation can be standardized at one boundary.
- Fundamental, corporate-action, and membership fields require typed extensions rather than ad hoc columns.

## Current gaps

The contract is documented and mostly followed but is not centrally validated. The Yahoo loader relies on provider auto-adjustment, cache files omit provenance, and current universe lists are not point in time. Add schema checks, immutable raw snapshots, and point-in-time universe membership before using research outputs for decisions.
