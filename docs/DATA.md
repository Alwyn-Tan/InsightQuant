# Data Contract and Provenance

## v0.1 Immutable Datasets

The v0.1 ETF workflow exposes one named daily dataset profile, **US ETF Core
10**, before any research run. Its immutable snapshot ID is a provenance key,
not a user-facing name.
Run the command from `backend/`:

~~~bash
python -m scripts.prepare_data
~~~

The command reads `.env` for `INSIGHTQUANT_CONFIG_ROOT` and
`INSIGHTQUANT_DATA_ROOT`; they default to the repository `configs/` and
`data/` directories. A snapshot contains immutable raw provider tables,
normalized `bars.parquet`, `validation.json`, and `manifest.json`. The manifest
records provider request details, checksums, actual coverage, adjustment policy,
validation output, and artifact locations. A later research run must reference
the internal snapshot ID rather than fetch fresh provider data. The command
prints the profile name first and the snapshot ID separately for diagnostics.

Raw tables preserve the provider's OHLCV fields and an explicit `session_date`
column. They are ignored by Git; use DVC or an artifact backup to reproduce a
snapshot across machines.

Docker mounts the host directory named by `INSIGHTQUANT_HOST_DATA_ROOT`
(default `./data`) at `/data`. Containers use `INSIGHTQUANT_DATA_ROOT=/data`,
so the preparation command run on the host and backtests run in Docker use the
same immutable snapshots.

If `data/` is deleted while the containers are running, recreate it and recreate
the backend and worker containers before preparing data again. The full recovery
procedure is in the [v0.1 user manual](V0.1_USER_MANUAL.md).

`DataService.load_dataset(dataset_id)` is the supported read path for research
and backtests. It verifies the full manifest lineage before returning bars. The
immutable contract's `(session_date, instrument_id)` index is exposed to the
backtest engine as `(date, ticker)` labels only; no price or volume value is
transformed. `DataService.list_datasets()` is the internal catalog view of
completed snapshots; the API returns only the newest verified snapshot for each
named dataset profile. Identical preparation settings and normalized bars reuse
the existing immutable snapshot rather than writing a duplicate one. A later
refresh may create a new immutable snapshot for the same profile, while old
snapshots remain addressable by existing runs.
Backtest workers require `dataset_id` and do not fetch provider data or generate
synthetic substitutes.

### Boundary validation

Daily US-ETF snapshots use the XNYS exchange calendar. Boundary conditions are
explicit rather than grouped into a generic partial-coverage warning:

| Code | Meaning | Severity |
| --- | --- | --- |
| `REQUEST_START_NON_TRADING_SESSION` | Requested start precedes the first XNYS session. | Warning |
| `REQUEST_START_MISSING_SESSIONS` | One or more historical XNYS sessions are absent at the start. | Error |
| `REQUEST_END_AWAITING_COMPLETED_SESSION` | Requested end includes the current or future incomplete XNYS session. | Warning |
| `REQUEST_END_NON_TRADING_SESSION` | Requested end falls after the last available session, with no missing exchange session. | Warning |
| `REQUEST_END_MISSING_SESSIONS` | One or more historical XNYS sessions are absent at the end. | Error |

For example, the initial request from `2007-01-01` to `2026-07-27` begins at
the `2007-01-03` session because XNYS was closed on January 1 and January 2,
2007. It ends at the completed `2026-07-24` session while July 27 is still
incomplete. These are warnings, not missing bars.

## Canonical market-data shape

The research engine expects a pandas `DataFrame` indexed by a two-level `MultiIndex`:

```text
index:   (date, ticker)
columns: open, high, low, close, volume
```

`date` should be a sorted trading-day timestamp and `ticker` a stable security identifier. OHLC values are numeric prices and `volume` is numeric traded volume. The v0.1 preparation workflow preserves raw unadjusted provider data and creates explicitly labelled provider-adjusted research prices. The timing-safe engine requires canonical bars with `open` and `close`; it does not accept a price-only wide panel. The immutable v0.1 dataset also preserves `high`, `low`, and `volume` for inspection and future research extensions.

The engine should reject or explicitly handle missing values before a result is relied on. Current factor implementations generally produce `NaN` until their lookback windows are available, but there is no central completeness validator yet.

## Loading immutable snapshots

`backend/data/service.py` is the only supported read path for v0.1 research and
backtests. It verifies a selected immutable manifest before it loads normalized
bars. Neither the API nor a worker can make an ad hoc provider request, use a
one-day cache, or infer a universe from a ticker name.

The preparation workflow is the only Yahoo Finance integration. It reads the
configured US ETF Core 10 universe, preserves raw provider tables, normalizes
the verified bars, and writes the manifest before a snapshot becomes visible to
the API.

## Provenance requirements

For a research result to be reproducible, persist at least:

- Provider and its version or snapshot identifier.
- Query dates, symbols/universe definition, field adjustments, and timezone.
- Ingestion timestamp and a checksum or immutable raw-data location.
- Factor and strategy parameters, code revision, rebalance schedule, and cost assumptions.
- Random seed and synthetic-data flag when a fallback or simulation is used.

The immutable manifest and its checksummed artifacts, not a runtime cache, are
the v0.1 research record. Provider revisions and corporate-action metadata still
need independent validation before results are relied on.

## Known data risks

- The configured static US ETF Core 10 universe is a contemporary snapshot and creates survivorship bias in historical tests.
- Yahoo Finance availability, revisions, and adjustment behavior are outside this project's control.
- Fundamental, macro, quality, and regime factors are not implemented because no point-in-time source dataset is ingested.
- Backtest workers reject an unavailable or invalid immutable dataset; they never substitute synthetic prices.

## Extension path

Add a provider-specific preparation adapter that writes the same canonical
contract and immutable manifest. Do not add a runtime loader that lets a
backtest or API request bypass preparation. A production-grade implementation
also needs point-in-time membership, delisting handling, durable source
snapshots, and an explicit corporate-action policy before factor work begins.
