# Factors

## Contract

Every factor implements `Factor` in `backend/factors/base.py`:

```python
class Factor(ABC):
    @property
    def name(self) -> str: ...

    @property
    def frequency(self) -> str: ...

    def compute(self, data: pd.DataFrame) -> pd.DataFrame: ...
```

Input is the canonical OHLCV panel described in [Data](DATA.md), indexed by `(date, ticker)`. Output is a `DataFrame` indexed the same way with one named factor-value column. Implementations generally unstack close prices, calculate a signal, and cross-sectionally z-score each date. Lookback observations produce missing values rather than being silently backfilled.

`FactorRegistry` is the runtime factory. Add a new factor class and register a stable key in `backend/factors/registry.py`; consumers obtain it with `FactorRegistry.get_factor(key, **parameters)`.

## Registered factors

| Key | Implementation | Frequency | Current calculation |
| --- | --- | --- | --- |
| `momentum` | `MomentumFactor` | Monthly | Long-window return excluding a short recent window |
| `trend` | `TrendFactor` | Weekly | Rolling linear-regression price slope, normalized by price |

## Interpretation caveats

The v0.1 registry intentionally exposes only price-derived momentum and trend.
Fundamental, macro, quality, regime, and risk-neutralized factors are out of
scope and must not be presented as available research.

## Implementation checklist

1. State the economic hypothesis, expected sign, frequency, and data availability lag.
2. Use only information that would have been known by the signal timestamp.
3. Return the canonical `(date, ticker)` index and a clear output column name.
4. Preserve `NaN` for insufficient data and document missing-value treatment.
5. Register the factor and test it on deterministic synthetic data.
6. Measure cross-sectional IC, turnover, decay, exposures, and out-of-sample performance before wiring it into a strategy.

The current tests check shape and basic computation. They do not establish factor efficacy, timing correctness, or economic validity.
