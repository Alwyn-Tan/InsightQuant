# AGENTS.md

InsightQuant is a quantitative research and backtesting platform. Changes should preserve reproducibility, separation between research and execution, and statistical validity.

## Source of truth

* Inspect the existing repository, tests, configuration files, and dependency files before making changes.
* Existing code and tests take precedence over this document when they conflict.
* Do not create directories or abstractions merely to match a planned architecture.
* Follow the existing module boundaries unless the task specifically requires an architectural change.

## Environment

* Python version: **3.12.11**
* Local environment:

```bash
source ~/.bash_profile && conda activate analyse
```

* For Docker execution, inspect `compose.yaml` or `docker-compose.yml` and use the services and commands defined there.
* Inspect `pyproject.toml`, dependency files, and existing scripts before choosing test, lint, or formatting commands.
* Do not add or upgrade dependencies unless required by the task. Explain any new dependency in the completion summary.

## Technical defaults

* Preserve the tabular-data library already used by the affected module.
* For new ordinary tabular code, prefer pandas unless Polars is already used nearby or measured performance requirements justify it.
* Use NumPy for numerical kernels and array-oriented calculations.
* Use matplotlib for static research output and Plotly when interactive output is required.
* Extend the repository's existing backtesting abstractions. Do not introduce a new backtesting framework unless explicitly requested.
* Keep external data-source integrations behind loader or connector interfaces.

## Implementation rules

* Read relevant schemas, configuration, factor definitions, and existing tests before implementing.
* Keep reusable logic in modules rather than notebooks.
* Keep simulation and backtest calculations deterministic and free of hidden side effects.
* Do not hardcode credentials, tokens, filesystem-specific secrets, or API keys.
* Do not commit raw market data, generated reports, model artifacts, or large output files.
* Do not introduce DVC or another data-versioning system unless it is already used or explicitly requested.
* Handle missing, stale, duplicated, and non-finite market data explicitly. Do not silently drop observations.
* Document important mathematical assumptions, timestamp conventions, frequency assumptions, fee models, slippage models, and adjustment methods.
* Use fixed random seeds when randomness is involved and record the seed in experiment output or configuration.

## Naming and typing

* Use `snake_case` for Python variables and functions.
* Use type hints for public functions and interfaces.
* Name mappings as `<values>_by_<key>` when this makes their structure clearer.
* Spell out database and domain identifiers at module boundaries, such as `factor_definition_id` rather than `factor`.
* Use plural names for collections and singular names for individual values.
* Avoid vague names such as `data`, `record`, `result`, or `target` when a more precise domain name is available.
* Established quantitative abbreviations such as `pnl`, `mtm`, `nav`, `ic`, and `isin` are acceptable.

## Quantitative correctness

For factor, strategy, portfolio, or backtest work:

* Prevent look-ahead bias and accidental future-data access.
* Make signal timestamps, execution timestamps, market calendars, time zones, and data availability assumptions explicit.
* Include transaction costs, fees and slippage when they are relevant to the conclusion.
* Separate in-sample, validation and out-of-sample results.
* Do not claim strategy viability based only on in-sample performance.
* Use synthetic or hand-calculated examples to verify important financial calculations.
* Report limitations when the available data cannot support a reliable conclusion.

For factor evaluation, consider the relevant subset of:

* Information coefficient and rank information coefficient
* Coverage and missingness
* Turnover
* Decay
* Stability across periods and market regimes
* Exposure and neutralization
* Out-of-sample behavior

For strategy evaluation, report relevant metrics such as:

* Return and volatility
* Sharpe ratio
* Maximum drawdown
* Turnover
* Transaction costs
* Benchmark-relative performance

Do not generate every metric mechanically when it is unrelated to the task.

## Testing

* Add or update tests for behavior changed by the task.
* Test financial calculations using small deterministic datasets with known expected results.
* Include edge cases involving missing values, empty inputs, duplicated timestamps, insufficient history and boundary dates when applicable.
* Run the narrowest relevant tests during development and the broader applicable test suite before completion.
* Do not weaken or delete tests merely to make a change pass.

## Scope and autonomy

* Proceed autonomously with reversible changes inside the requested scope.
* Ask before destructive operations, database migrations, major architectural changes, new external services, or material expansion of scope.
* Do not refactor unrelated modules while implementing a focused task.
* When requirements are ambiguous, inspect existing patterns and choose the smallest reasonable implementation.

## Completion report

When finishing a task, report:

* What was changed and why
* Files changed
* Tests and validation performed
* New dependencies or configuration changes
* Important assumptions
* Known limitations or remaining validation
* Whether quantitative results are in-sample, out-of-sample, simulated, or unverified
