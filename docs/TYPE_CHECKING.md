# Type-Checking Policy and Rollout

## Purpose

Use Pyright to find actionable Python defects without turning third-party
library inference gaps into a stream of misleading edits or blanket ignores.
This policy applies to `backend/` and `tests/`. It complements, rather than
replaces, runtime validation and deterministic tests for market-data and
backtest calculations.

The intended checker is Pyright. VS Code Pylance uses the Pyright analysis
engine, but an editor alone is not a reproducible project check. The same
Pyright version and configuration must run locally and in CI.

## Principles

1. Fix a real defect rather than suppressing it.
2. Add type information where an external or dynamic value enters the codebase,
   not repeatedly at every use site.
3. Keep pandas, SQLAlchemy, and other dynamic-library workarounds in small
   adapters or helpers.
4. A suppression is acceptable only for a verified checker limitation, and it
   must be scoped to one line and name the Pyright rule it suppresses.
5. Type checking does not establish financial correctness. Preserve explicit
   data validation and deterministic tests for timing, prices, costs, and
   portfolio behavior.

## Current Starting Point

The repository has `pyrightconfig.json` with Python 3.12, `backend` and
`tests` included, and `basic` checking enabled. Before treating diagnostics as
a project gate, make the command-line checker reproducible and remove any
machine-specific interpreter paths from committed configuration.

## Phase 1: Make Pyright Reproducible

### 1. Select and pin one CLI version

1. In a short tooling pull request, add the successfully trialled Pyright
   release as an exact development dependency in `backend/pyproject.toml`.
2. Record the same resolved version in the project's dependency-management
   mechanism when one is introduced. Do not rely on whatever version an editor
   extension happens to bundle.
3. Do not add `pandas-stubs` yet. First measure the baseline with the pandas
   annotations already installed; evaluate stubs as a separate, reversible
   experiment.

The development dependency should have this shape, with the approved release
substituted for the placeholder:

```toml
[project.optional-dependencies]
dev = [
    # Existing development tools...
    "pyright==<approved-version>",
]
```

### 2. Use a portable configuration

`venvPath` is an absolute host-specific setting. Prefer the interpreter
selected by VS Code and the active environment in CI/local shells. Keep
repository configuration focused on source roots and Python compatibility:

```json
{
  "include": ["backend", "tests"],
  "extraPaths": ["backend"],
  "pythonVersion": "3.12",
  "typeCheckingMode": "basic"
}
```

Developers should select the `analyse` interpreter in VS Code. The local
command should run after activating that same environment:

```bash
source ~/.bash_profile
conda activate analyse
python -m pip install -e "backend[dev]"
pyright --version
pyright
```

The exact installation command may change if the repository later adopts a
lockfile or a different environment manager; the required outcome does not:
the command invoked in the editor, terminal, and CI must use the pinned version
and the Python 3.12 environment.

### 3. Add the CI gate only after the baseline is understood

Add a CI step that installs the development dependencies and runs:

```bash
pyright
```

Do not merge a CI job that is permanently allowed to fail. First classify the
current diagnostics and either fix, centralize, or deliberately exclude each
one. Once the baseline is clean, the job prevents new diagnostics from being
introduced.

## Phase 2: Perform the Initial Audit

Run a full check from the repository root. Keep a temporary machine-local JSON
report for sorting; do not commit generated reports or editor caches.

```bash
pyright --outputjson > /tmp/insightquant-pyright.json
```

For every diagnostic, assign one category before changing code:

| Category | Meaning | Required response |
| --- | --- | --- |
| Defect | The code can fail or violate its declared contract. | Fix the code and add or update a focused test. |
| Missing local type | The runtime invariant is known but absent from the local API. | Add a precise annotation, `TypeGuard`, protocol, or boundary validation. |
| Third-party limitation | Correct use of a dynamic or incompletely typed dependency. | Contain a cast or narrow suppression in a shared adapter. |
| Generated or dynamic boundary | Framework code cannot reasonably be checked in its generated form. | Exclude the smallest path possible, with a comment explaining why. |
| Configuration mismatch | CLI, interpreter, import paths, or package versions do not match runtime. | Correct tooling/configuration; do not suppress the symptom. |

Track the initial audit in the pull request or an issue. Each entry should list
the path, rule name, category, owner, and intended disposition. This prevents a
large initial cleanup from becoming a collection of unexplained type comments.

## Phase 3: Apply the Right Fix Pattern

### Ordinary application code

Make public function parameters and return values concrete. Narrow optional
values before using them, check external payloads at the API boundary, and use
the repository's Pydantic models for structured records. A missing database
row, an absent artifact, or an optional API field is normally a real issue,
not a candidate for suppression.

### Pandas and canonical market data

`pd.DataFrame` types do not express the project's column schema or MultiIndex
levels. Static checking cannot prove that a general `DataFrame` has `close`,
that it is indexed by `(date, ticker)`, or that unstacking makes a wide panel.
Validate and narrow those facts once at the module boundary.

Use helpers with explicit contracts, for example:

```python
def close_panel_from_bars(bars: pd.DataFrame) -> pd.DataFrame:
    if "close" not in bars.columns:
        raise ValueError("Canonical bars must include close")

    close_by_date_ticker = bars["close"]
    if not isinstance(close_by_date_ticker, pd.Series):
        raise ValueError("Canonical close column must be one-dimensional")

    close_panel = close_by_date_ticker.unstack(level="ticker")
    if not isinstance(close_panel, pd.DataFrame):
        raise ValueError("Canonical bars must have a ticker index level")
    return close_panel
```

Place helpers like this near the shared factor-data contract, then have factors
consume their result. Do not copy structural checks or Pylance workarounds into
every factor. Add deterministic tests for a normal panel, a missing `close`
column, an absent ticker level, missing values, and insufficient history.

For one known false positive that remains after the helper has a concrete
input, a narrow suppression is preferable to a misleading rewrite:

```python
# `wide_values` has been validated as a pandas DataFrame by this helper.
return wide_values.stack().to_frame(factor_name)  # pyright: ignore[reportCallIssue]
```

The accompanying helper docstring or nearby comment must state the runtime
invariant (here, that `wide_values` is a pandas `DataFrame`). Do not use a bare
`# type: ignore`, a file-level ignore, or an ignore without the rule name.

### SQLAlchemy, Celery, and framework boundaries

Type repository/service interfaces, request and response schemas, and task
payloads. Keep framework-specific casts at a dependency-injection or adapter
boundary. Do not spread framework implementation types through strategy or
backtest code.

### External data and JSON

Parse provider responses into existing Pydantic contracts or explicitly
validated tabular forms before they reach calculations. This improves both
Pyright results and reproducibility: factor and backtest code should not need
to reason about unvalidated provider payloads.

## Phase 4: Consider `pandas-stubs` Separately

After the initial baseline is clean, trial a pandas-stubs release compatible
with the installed pandas version in an isolated pull request.

1. Install the candidate stub package as a development dependency only.
2. Run Pyright and the focused data/factor/backtest tests.
3. Compare new diagnostics against actual runtime behavior.
4. Keep the stubs only if they improve useful coverage without creating a large
   set of incorrect diagnostics.

Do not add stubs merely to make a single `.stack()` diagnostic disappear.
Stubs may be more precise, but they cannot represent every dynamic pandas
operation or this project's semantic data contract.

## Phase 5: Increase Coverage Gradually

Keep global checking at `basic` while the project is being normalized. After
the baseline is stable, apply stricter checking selectively to low-dynamic,
high-value modules such as:

- `backend/data/contracts.py`
- API schemas and service interfaces
- configuration and provenance helpers
- pure numerical utilities with NumPy inputs/outputs

Do not turn on strict mode globally as a scorekeeping exercise. Expand it only
when a module can meet the stricter standard without pervasive suppressions.

## Pull Request Checklist

For backend changes:

1. Run `pyright` in the configured Python 3.12 environment.
2. Run the narrowest relevant tests, then the applicable broader suite.
3. Fix genuine diagnostics; do not hide them with an ignore.
4. For a new cast or suppression, explain the runtime invariant and keep it at
   the adapter/helper boundary.
5. For tabular changes, retain explicit handling of missing, duplicated, and
   non-finite market data, plus the relevant deterministic financial tests.

## Definition of Done

The rollout is complete when:

- the pinned Pyright CLI runs locally and in CI;
- `pyrightconfig.json` has no machine-specific committed interpreter path;
- all initial diagnostics have been resolved, centralized, or narrowly
  documented;
- CI fails on new Pyright diagnostics;
- pandas workarounds live in shared data/factor helpers rather than individual
  calculations; and
- stricter checking is enabled only in modules that can sustain it.
