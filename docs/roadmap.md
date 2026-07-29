# InsightQuant Product Vision and Development Roadmap

*A dual-mode personal quant platform for manual research, automated discovery, multi-market backtesting, model training, and controlled deployment*

**Version:** 1.0  
**Date:** 22 July 2026  
**Basis:** Current InsightQuant implementation audit and a review of contemporary quant research and trading frameworks.

**North-star statement**

> **Build a personal, inspectable, multi-market quant laboratory that is excellent for hands-on research and equally capable of bounded automated discovery - with one shared, reproducible engine underneath both.**

**Scope note**  
InsightQuant is not intended to be an institutional compliance platform. It is a personal research and trading system. It may later consume alternative-data outputs from InsightRAG, but generic RAG and social-media intelligence are deliberately outside the initial scope.

# Document Guide

This document combines the product vision, manual and automated operating modes, target architecture, multi-market design, research discipline, development milestones, sequencing, and practical technology choices for InsightQuant.

> **How to read the roadmap**
>
> Sections 1-5 define what the product is. Sections 6-11 define how it should work. Section 12 contains the milestone plan and exit gates. Sections 13-16 provide sequencing, success measures, risks, and external reference points.

| **Section** | **Purpose**                                        |
|-------------|----------------------------------------------------|
| 1           | Executive Summary                                  |
| 2           | Product Definition and Boundaries                  |
| 3           | The Three Control Modes                            |
| 4           | End-to-End User Experience                         |
| 5           | Design Principles                                  |
| 6           | Target System Architecture                         |
| 7           | Multi-Market Scope                                 |
| 8           | Research Objects and Inventories                   |
| 9           | Manual Research Workbench                          |
| 10          | Automated Research, Factor Mining, and LLM Control |
| 11          | Validation, Promotion, and Capital Control         |
| 12          | Milestone Roadmap                                  |
| 13          | Recommended Delivery Sequence                      |
| 14          | Success Metrics                                    |
| 15          | Major Risks and Guardrails                         |
| 16          | Technology and Research References                 |
| Appendix    | Current-State Gap Map                              |

# 1. Executive Summary

InsightQuant should become a personal, multi-market quantitative research and trading platform that combines a fast, easy-to-use manual workbench with assisted and autonomous research. It should support US ETFs, futures, and crypto; manage factors, strategies, models, experiments, portfolios, and risk as versioned objects; and allow an LLM or automated mining process to operate the same infrastructure that a human uses manually.

The project should not be optimized for the number of factors, the sophistication of the user interface, or the amount of agent activity. It should be optimized for the speed and reliability with which it can convert an idea into a reproducible experiment, reject weak or overfit candidates, and move only robust strategies toward paper trading and limited capital.

> **Core product equation**
>
> Manual control + assisted research + bounded automation + reproducible infrastructure + multi-market realism = InsightQuant.

The development strategy is therefore staged. First, the existing demo must become honest and deterministic. Next, InsightQuant must become an excellent manual ETF research platform with credible data, timing, accounting, and experiment persistence. Only then should it expand to futures and crypto, introduce a typed factor inventory, add a model laboratory, and layer LLM-assisted and autonomous research on top. Paper trading and controlled live deployment come after research credibility, not before it.

# 2. Product Definition and Boundaries

## 2.1 Ultimate goal

> **Ultimate goal**
>
> InsightQuant is a personal autonomous quant laboratory and trading cockpit that helps its owner discover, understand, test, reject, improve, paper-trade, and cautiously deploy systematic strategies across ETFs, futures, and crypto.

The platform should continuously support the following loop:

```text
Internet, papers, code, market data, and user hypotheses
-> factor and model ideas
-> implementation and replication
-> fast screening and robust validation
-> strategy construction and portfolio simulation
-> paper trading and controlled deployment
-> live feedback, degradation analysis, and new research
```

## 2.2 What makes it different

- It treats manual and automated research as equal first-class workflows.
- It stores factors, strategies, models, and experiments as inspectable, reusable, versioned objects rather than disposable scripts.
- It combines fast research screening with a more realistic event-driven verification path.
- It is multi-market but does not hide the different economics of ETFs, futures, and crypto.
- It records the number of ideas and configurations tested, making automated mining auditable rather than presenting only the winner.
- It uses LLMs for research, orchestration, explanation, and code proposals while keeping accounting, fills, constraints, and capital controls deterministic.

## 2.3 Explicit boundaries

| **Included in InsightQuant**                                                                                       | **Deferred or external**                                            |
|--------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| Market data, factors, strategies, backtesting, model training, portfolio/risk, paper trading, LLM research control | Generic document RAG and broad social-media intelligence            |
| Narrow research retrieval for papers, repositories, formulas, and source evidence                                  | A second general-purpose knowledge platform                         |
| Personal execution workflows with strict limits                                                                    | Institution-scale compliance, reporting, entitlement, or operations |
| Alternative-data API inputs later                                                                                  | Duplicating InsightRAG inside InsightQuant                          |

# 3. The Three Control Modes

InsightQuant should expose three control modes over the same underlying research services. A factor calculated manually, proposed by an LLM, or generated by an automated miner must be represented identically once it enters the system.

| **Mode**            | **Who leads**                            | **Typical use**                                                                                        | **Capital authority**       |
|---------------------|------------------------------------------|--------------------------------------------------------------------------------------------------------|-----------------------------|
| Manual              | User                                     | Explore data, define factors, build strategies, configure backtests, train models, compare experiments | User only                   |
| Assisted            | User with LLM support                    | Explain results, propose implementations, find weaknesses, generate bounded variants, plan tests       | User only                   |
| Autonomous research | Agent within an explicit campaign budget | Search sources, replicate papers, mine factors, train candidates, run validation gates                 | No direct capital authority |

## 3.1 One engine, multiple clients

```text
Manual UI
Notebook / SDK
LLM Assistant
Research Agents
Scheduled Jobs
│
▼
Data -> Factors -> Strategies -> Backtests -> Models -> Portfolios -> Risk
│
▼
Experiments and Artifacts
```

There must not be a separate manual backtester and agent backtester. The user interface, Python SDK, notebook, LLM tools, and automated campaigns should call the same typed APIs and persist the same artifacts.

## 3.2 Bidirectional handoff

| **Direction**            | **Required experience**                                                                                                                   |
|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| Automatic to manual      | Open an agent-generated factor or strategy directly in the manual workbench, inspect its source and tests, modify it, and rerun it.       |
| Manual to assisted       | Select a manual factor or strategy and ask the assistant to critique, explain, replicate, stress, or generate controlled variants.        |
| Manual to autonomous     | Turn a research object into a bounded campaign with an objective, market, dataset, evaluation protocol, trial budget, and stopping rules. |
| Autonomous to deployment | Only candidates that pass deterministic promotion gates may move into paper trading; capital allocation remains a separate user decision. |

# 4. End-to-End User Experience

## 4.1 Manual journey

| **Step**            | **Manual experience**                                                                                                              |
|---------------------|------------------------------------------------------------------------------------------------------------------------------------|
| Explore             | Choose market, universe, dates, data fields, and quality filters. Inspect coverage, missingness, outliers, liquidity, and regimes. |
| Form a hypothesis   | Write the economic or behavioral rationale, expected direction, horizon, and failure conditions.                                   |
| Create a factor     | Use a formula editor, visual builder, Python extension, or saved template. Preview values and timing.                              |
| Evaluate the factor | Review IC, rank IC, quantile spread, decay, turnover, exposures, subperiods, and similarity to inventory factors.                  |
| Build a strategy    | Combine universe, eligibility, factors or forecasts, selection, weighting, rebalance, constraints, and execution assumptions.      |
| Backtest            | Run fast research estimates and, for survivors, realistic portfolio simulations with holdings, cash, trades, and costs.            |
| Compare and save    | Compare experiments, save the exact configuration and artifacts, annotate findings, and promote or reject the candidate.           |

## 4.2 Assisted journey

The assistant should understand the selected object and current context. It may answer questions such as:

- Why did this strategy underperform after 2024?
- Find recent research that supports or contradicts this factor.
- Create three lower-turnover variants, with at most 30 total trials.
- Explain the difference between the fast research result and the event-driven verification.
- Open the strongest candidate in the strategy builder and show every changed assumption.

## 4.3 Autonomous campaign journey

An autonomous research campaign begins with a contract, not a vague instruction. The user specifies the objective, allowed markets, datasets, operator library, maximum trials, compute budget, validation protocol, prohibited data, and stopping conditions.

```yaml
Campaign: Discover medium-horizon crypto perpetual factors
Markets: BTC, ETH, SOL perpetuals on approved venues
Inputs: price, volume, funding, open interest
Max trials: 2,000
Validation: walk-forward + costs + stability + trial correction
Promotion ceiling: CANDIDATE only
Live trading: prohibited
```

The campaign output should include all attempted candidates, rejection reasons, source lineage, compute cost, and a small set of survivors. The winning result alone is never sufficient.

# 5. Design Principles

| **Principle**                          | **Meaning**                                                                                                                                                            |
|----------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Manual and automatic parity            | Every automated object is manually inspectable and editable; every manual object can be used by automation.                                                            |
| Stable core, dynamic research layer    | Accounting, timing, data contracts, and experiment storage change slowly. Factors, strategies, models, prompts, and campaigns evolve quickly through typed interfaces. |
| Reproducibility before sophistication  | The same data snapshot, configuration, and code revision must reproduce the same result.                                                                               |
| Explicit market mechanics              | ETF corporate actions, futures contracts and rolls, and crypto funding and venue rules are modeled rather than normalized away.                                        |
| Evidence before promotion              | Candidates advance through gates based on validity, out-of-sample evidence, costs, robustness, and paper behavior.                                                     |
| Fast screening, realistic verification | Use vectorized engines to reject ideas quickly and event-driven simulation to validate serious candidates.                                                             |
| LLM outside the accounting kernel      | LLMs may propose and orchestrate; deterministic code calculates returns, fills, positions, constraints, and risk.                                                      |
| Automation is bounded                  | Every campaign has a trial budget, allowed tools, stop conditions, and maximum promotion level.                                                                        |
| Simple baselines are mandatory         | Complex factors and models must beat equal weight, simple momentum/trend, and basic linear or tree baselines after costs.                                              |
| No silent degradation                  | Missing data, skipped factors, synthetic data, constraint failures, and fallback behavior are explicit warnings or failures.                                           |

# 6. Target System Architecture

## 6.1 Logical architecture

```text
Clients
Manual Web UI | Python SDK / Notebook | LLM Assistant | Research Agents | Scheduler
│
▼
Application and Orchestration
API | Campaign Manager | Task Queue | Run Lifecycle | Permissions | Notifications
│
▼
Research Services
Data Catalog | Factor Engine | Strategy Engine | Model Lab | Fast Backtest | Validator
│
▼
Portfolio Services
Instrument Master | Event-Driven Simulation | Portfolio Ledger | Risk | Paper Trading
│
▼
Storage
Parquet / Object Artifacts | DuckDB Analytics | PostgreSQL Metadata | ML Model Artifacts
```

## 6.2 Stable core services

| **Service**          | **Responsibilities**                                                                                                            |
|----------------------|---------------------------------------------------------------------------------------------------------------------------------|
| Instrument master    | Symbols, venues, asset classes, currencies, calendars, tick/lot sizes, futures multipliers and expiries, crypto contract types. |
| Data catalog         | Raw snapshots, normalization, validation, manifests, lineage, provider metadata, adjustment policy, and dataset versions.       |
| Experiment registry  | Configuration, code revision, trial lineage, state transitions, warnings, results, and artifact references.                     |
| Portfolio ledger     | Cash, positions, margin, orders, fills, costs, funding, rolls, valuations, and reconciliation.                                  |
| Validation framework | Timing tests, leakage checks, walk-forward protocols, cost sensitivity, parameter stability, and multiple-testing controls.     |
| Risk kernel          | Exposure, concentration, volatility, drawdown, liquidity, limits, and strategy health calculations.                             |

## 6.3 Dynamic research layer

- Factor formulas and implementations.
- Strategy templates and generated variants.
- Feature sets and prediction targets.
- Model families and hyperparameters.
- LLM prompts, tools, and research-agent workflows.
- Market-specific datasets and adapters.
- Research reports, dashboards, and visualizations.

## 6.4 Two-speed backtesting

| **Engine**            | **Purpose**                                                                                      | **Required fidelity**                                                                       | **Output label**    |
|-----------------------|--------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|---------------------|
| Fast research engine  | Thousands of factor calculations, ranking tests, parameter sweeps, and broad candidate rejection | Correct timing and costs at research approximation level; optimized vectorized processing   | RESEARCH_ESTIMATE   |
| Event-driven verifier | Serious candidate validation and later paper/live continuity                                     | Orders, fills, positions, cash, margin, funding, rolls, venue calendar, and rejected orders | VERIFIED_SIMULATION |

InsightQuant may build its own fast research engine while using or integrating a mature event-driven engine for independent verification. NautilusTrader is a strong candidate to investigate because it emphasizes shared strategy semantics across backtest and live modes; LEAN is a useful multi-asset benchmark. See References [R3]-[R5].

# 7. Multi-Market Scope

A shared platform does not imply a single simplistic data or P&L model. The common layer should standardize identifiers, timestamps, artifacts, and interfaces; market adapters should preserve the mechanics that affect real returns.

| **Market**        | **Initial strategy opportunities**                                                                    | **Non-negotiable mechanics**                                                                                                     |
|-------------------|-------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| US ETFs           | Momentum rotation, trend, volatility allocation, defensive/risk-on regimes, cross-sectional selection | Trading calendar, splits/dividends, bid-ask and fees, benchmark, delisting/replacement policy, next-bar timing.                  |
| Futures           | Time-series momentum, cross-market trend, carry, term structure, seasonality, macro allocation        | Actual contracts, multiplier, expiry, first notice, last trade, roll policy, settlement, margin, continuous-to-tradable mapping. |
| Crypto spot       | Momentum, mean reversion, cross-sectional selection, liquidity and volatility regimes                 | 24/7 time, venue identity, fragmented prices, fees, symbol/contract metadata, missing history, custody/exchange risk.            |
| Crypto perpetuals | Funding carry, basis, momentum, open-interest and liquidation-related signals                         | Funding cash flows, mark/index prices, leverage, margin, liquidation, exchange-specific contract and timestamp semantics.        |

## 7.1 Recommended market sequence

1. US ETFs first: simplest credible vertical slice and best environment for improving manual research usability.
2. Futures second: forces correct instrument, roll, multiplier, margin, and cross-market abstractions.
3. Crypto spot and perpetuals third: adds 24/7 operation, fragmented venues, funding, and exchange-specific risk.

The multi-market kernel should be designed early, but each market should be activated only after its accounting and data tests are complete.

# 8. Research Objects and Inventories

The platform should replace loosely connected functions with explicit research objects. These objects are the common language between manual work, LLM assistance, automated campaigns, and deployment.

| **Object**        | **Minimum contents**                                                                                  |
|-------------------|-------------------------------------------------------------------------------------------------------|
| Dataset           | Snapshot, provider, fields, symbols, dates, validation, checksum, lineage.                            |
| Universe          | Membership rules or versioned members, eligibility and liquidity policy.                              |
| Factor            | Rationale, source, formula/code, inputs, timing, parameters, normalization, diagnostics, status.      |
| Strategy          | Hypothesis, universe, signals, selection, weighting, rebalance, constraints, execution assumptions.   |
| Model             | Dataset, features, label, training/validation windows, parameters, artifact, predictions, evaluation. |
| Experiment        | Exact inputs, trial lineage, code revision, outputs, warnings, costs, metrics, reports.               |
| Research campaign | Objective, source scope, allowed operators/tools, trial and cost budgets, gates, results.             |
| Portfolio         | Strategy allocations, positions, cash, target exposures, constraints, performance and attribution.    |
| Risk policy       | Limits, monitoring rules, actions, and escalation or kill conditions.                                 |

## 8.1 Factor lifecycle

```text
DISCOVERED -> EXTRACTED -> IMPLEMENTED -> REPLICATED -> SCREENED
-> ROBUST -> PAPER_TESTING -> APPROVED -> ACTIVE
-> DEGRADED -> RETIRED
```

An internet-discovered or mined factor begins as DISCOVERED. Automation cannot directly assign APPROVED or ACTIVE status. Manual factors use the same lifecycle and the same evidence requirements.

## 8.2 Factor definition and DSL

A typed factor language should allow formulas to be represented as data, validated for timing, compared structurally, and executed consistently across the manual workbench and mining engine.

```yaml
inputs: close, volume, funding_rate, open_interest
operators: lag, delta, rolling_mean, rolling_std, rank, zscore, corr, decay
constraints: max_depth, max_lookback, no_future_reference, valid_units
output: FactorSpec + executable plan + lineage + tests
```

Python extensions remain necessary for advanced factors, but the typed DSL should cover common price, volume, volatility, carry, and cross-sectional operations and provide a safe search space for automatic mining.

# 9. Manual Research Workbench

> **Manual mode is not secondary**
>
> The manual platform must be useful even if every LLM and automated agent is disabled. It is the primary environment for understanding markets, debugging ideas, and exercising judgment.

## 9.1 Data explorer

- Market and universe selector.
- Dataset version and provider selector.
- Coverage, missingness, staleness, outlier, and liquidity views.
- Price, return, volatility, correlation, and regime diagnostics.
- Raw-versus-adjusted and continuous-versus-contract views where relevant.

## 9.2 Factor laboratory

- Formula editor, visual builder, template gallery, and Python extension.
- Point-in-time preview and signal timestamp inspection.
- Distribution, coverage, quantile returns, IC/rank IC, decay, turnover, and exposure analysis.
- Factor similarity search and duplicate warnings.
- Side-by-side versions and one-click conversion to a saved factor.

## 9.3 Strategy builder

```text
Universe -> eligibility -> signals/models -> combination -> selection
-> weighting -> rebalance -> constraints -> execution -> benchmark
```

- Every component is separately editable and versioned.
- A generated strategy opens in the same builder as a manual strategy.
- Changes show a readable diff of assumptions.
- Templates cover rotation, cross-sectional selection, trend, carry, mean reversion, and forecast portfolios.

## 9.4 Backtest and experiment comparison

- Fast preview with clear approximation label.
- Detailed simulation with holdings, cash, orders, fills, costs, and warnings.
- Side-by-side runs, parameter sensitivity, subperiods, regimes, benchmarks, and cost stress.
- Save, clone, annotate, share with the assistant, or promote to paper testing.
- Reproduce any historical run from its stored manifest.

## 9.5 Model laboratory

- Select features and targets from versioned objects.
- Define train, validation, test, and walk-forward windows.
- Train simple linear, tree, boosting, and later neural models.
- Compare predictive metrics and actual portfolio outcomes.
- Inspect feature importance, prediction stability, calibration, and trading interpretation.
- Register model versions and convert predictions into factor or strategy inputs.

# 10. Automated Research, Factor Mining, and LLM Control

## 10.1 Literature and internet research pipeline

```text
Search -> source ranking -> methodology extraction -> data feasibility
-> FactorSpec -> sandboxed implementation -> tests -> replication
-> robustness evaluation -> inventory candidate -> human review
```

The source hierarchy should distinguish original papers, official datasets, and author code from practitioner research, repositories, blogs, and social media. Lower-trust sources may generate hypotheses but require independent reconstruction before promotion.

## 10.2 Research-agent roles

| **Role**          | **Responsibility**                                                                                        |
|-------------------|-----------------------------------------------------------------------------------------------------------|
| Scout             | Find papers, datasets, code, contradictory evidence, and market specifications.                           |
| Researcher        | Extract the hypothesis, economic mechanism, formula, timing, and original test design.                    |
| Data auditor      | Determine whether required point-in-time fields and history are available without leakage.                |
| Implementer       | Produce a typed factor or sandboxed extension plus unit and timing tests.                                 |
| Replication agent | Attempt to reproduce the source result and document deviations.                                           |
| Skeptic           | Search for leakage, unstable assumptions, duplicated factors, weak periods, and alternative explanations. |
| Validator         | Run standardized screening, walk-forward, cost, robustness, and trial-adjustment protocols.               |
| Librarian         | Create the inventory record with sources, lineage, status, and complete experiment links.                 |

## 10.3 Automatic factor mining

InsightQuant should eventually support three complementary discovery methods:

| **Method**             | **Description**                                                                | **Primary risk**                                                       |
|------------------------|--------------------------------------------------------------------------------|------------------------------------------------------------------------|
| Literature replication | Recreate published or practitioner factors from sources and official datasets. | Ambiguous definitions, unavailable data, publication bias.             |
| Symbolic mining        | Search a typed grammar of market inputs and rolling/cross-sectional operators. | Enormous search space and false discoveries.                           |
| Learned factors        | Train models whose out-of-sample predictions become versioned signals.         | Leakage, instability, opaque complexity, and weak trading translation. |

The factor miner must record the complete number of candidates and configurations tested. Promotion statistics must account for the search process; otherwise, the winning backtest is misleading. The Probability of Backtest Overfitting and Deflated Sharpe Ratio literature provides useful methods and motivation. See [R13]-[R14].

## 10.4 Strategy factory

Automated strategy generation should initially assemble tested components rather than produce unrestricted end-to-end scripts. A strategy specification combines universe, eligibility, factor/model signals, selection, weighting, rebalance, constraints, risk overlay, and execution model.

| **Template**              | **Generated decisions**                                                                     |
|---------------------------|---------------------------------------------------------------------------------------------|
| Cross-sectional selection | Rank, select top/bottom group, weight, rebalance.                                           |
| Time-series trend         | Estimate direction by instrument, scale by risk, combine markets.                           |
| Rotation                  | Select strongest ETFs/sectors/assets and assign residual cash or defensive allocation.      |
| Carry                     | Rank futures curves or crypto funding/basis opportunities with momentum and crash controls. |
| Mean reversion            | Detect deviations, define entry/exit/timeout, and control liquidity.                        |
| Forecast portfolio        | Convert model forecasts and risk estimates into constrained target weights.                 |

## 10.5 LLM control layer

The LLM should be a provider-independent research and control layer with structured tools, permissions, budgets, and complete logs.

| **LLM may**                                                                                                                                                     | **LLM must not**                                                                                                                                                    |
|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Search, summarize, compare sources, form hypotheses, propose FactorSpecs, generate tests, explain results, plan experiments, and orchestrate bounded campaigns. | Calculate authoritative P&L, determine fills, silently change assumptions or risk limits, approve candidates, or submit live orders outside deterministic controls. |
| Ask the platform to execute typed operations and interpret returned artifacts.                                                                                  | Bypass data validation, experiment logging, trial budgets, promotion gates, or user capital approval.                                                               |

## 10.6 InsightRAG boundary

```text
InsightRAG
-> ResearchEvidence / AlternativeSignal API
-> InsightQuant dataset or factor input
```

InsightQuant should initially include only narrow retrieval for quant papers, formulas, code, specifications, and evidence. Broad social-media analysis and generic RAG remain in InsightRAG. Later, InsightRAG can publish versioned, timestamped signals with source, entity, topic, confidence, and model version.

# 11. Validation, Promotion, and Capital Control

> **Primary discipline**
>
> InsightQuant should be designed as much to reject false discoveries as to generate ideas. Automation increases the number of trials, so it must also strengthen statistical, economic, and operational rejection gates.

| **Promotion gate**               | **Required evidence**                                                                                                                                 |
|----------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------|
| Gate 1: Technical validity       | No future data, valid timestamps, sufficient coverage, deterministic execution, unit/timing tests, and explicit missing-data behavior.                |
| Gate 2: Signal evidence          | Stable direction, meaningful IC or forecast skill, sensible decay, measurable turnover, and non-duplication versus the inventory.                     |
| Gate 3: Robust backtest          | After-cost results, out-of-sample/walk-forward performance, parameter and subperiod stability, conservative execution, and recorded trial correction. |
| Gate 4: Independent verification | Event-driven accounting reconciles; market-specific funding, rolls, margin, corporate actions, and constraints are represented.                       |
| Gate 5: Paper trading            | Signals arrive on time, live data quality is acceptable, simulated fills are plausible, and daily reconciliation is complete.                         |
| Gate 6: Small capital            | Very limited allocation, explicit stop rules, human approval, and no automatic scaling.                                                               |
| Gate 7: Scale or retire          | Allocation changes are based on live evidence, capacity, portfolio fit, and operational stability; degradation triggers reduction or retirement.      |

## 11.1 Strategy capital states

```text
RESEARCH_ONLY -> PAPER -> SHADOW -> SMALL_CAPITAL -> NORMAL_CAPITAL
-> REDUCED -> PAUSED -> RETIRED
```

Autonomous research may promote a strategy only within the research lifecycle. Moving from PAPER to SMALL_CAPITAL requires explicit user approval. Scaling beyond small capital requires live evidence and portfolio-level review.

## 11.2 Minimum validation report

- Dataset and code lineage.
- Signal and execution timing.
- Gross and net performance.
- Benchmark and simple baseline comparison.
- Turnover, fees, slippage, funding, and roll costs.
- Walk-forward and true holdout results.
- Parameter and cost sensitivity.
- Subperiod, regime, and market decomposition.
- Concentration and exposure analysis.
- Candidate/trial count and multiple-testing adjustment.
- Failure cases, warnings, and conditions under which the idea should be rejected.

# 12. Milestone Roadmap

The roadmap is ordered to make the manual platform useful early while creating the foundation required for safe automation. Milestones are capability gates, not dates. A later milestone should not be started merely because the earlier UI looks complete; its exit criteria must be satisfied.

## M0 - Honest and Stable Demo

| **Goal**                                                                   | **Key deliverables**                                                                                                                                        | **Exit gate**                                                                                    |
|----------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------|
| Remove misleading behavior and make the current application deterministic. | Fix Docker/API flow; eliminate silent synthetic fallback and factor skipping; disable misleading proxy factors; structured errors; deterministic demo data. | A submitted run maps exactly to its result; failed real data stays failed; demo is reproducible. |

## M1 - Shared Research Spine

| **Goal**                                                                                       | **Key deliverables**                                                                                                                          | **Exit gate**                                                                                       |
|------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| Create the common object, run, and artifact infrastructure used by manual and automated modes. | Atomic ResearchRun; dataset manifests; status lifecycle; artifact store; code/config provenance; warnings and failures; basic inventory APIs. | Any run can be reopened and reproduced from stored data snapshot, configuration, and code revision. |

## M2 - Manual US ETF Workbench v1

| **Goal**                                                                               | **Key deliverables**                                                                                                                                                             | **Exit gate**                                                                                           |
|----------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------|
| Deliver a genuinely useful manual research and backtesting product on a narrow market. | Data explorer; factor lab; component strategy builder; next-bar timing; holdings/cash ledger; costs; experiment comparison; equal-weight, momentum, trend, volatility baselines. | A user can move from hypothesis to saved, walk-forward ETF experiment without writing application code. |

## M3 - Multi-Market Kernel

| **Goal**                                                                         | **Key deliverables**                                                                                                                                                | **Exit gate**                                                                                     |
|----------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| Generalize data, instruments, accounting, and simulation for futures and crypto. | Instrument master; market calendars; futures contracts/rolls/multipliers/margin; crypto venues; perpetual funding; multi-currency valuation; market-specific tests. | ETF, futures, and crypto portfolios reconcile correctly without hiding market-specific mechanics. |

## M4 - Factor DSL and Inventory

| **Goal**                                                                                      | **Key deliverables**                                                                                                                            | **Exit gate**                                                                             |
|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| Make factors searchable, versioned, comparable, and safe for both manual creation and mining. | Typed operators; parser/AST; timing validator; lineage; lifecycle; diagnostics; similarity search; source metadata; Python extension interface. | Every factor is reproducible, inspectable, testable, and comparable regardless of origin. |

## M5 - Model Laboratory

| **Goal**                                                                                 | **Key deliverables**                                                                                                                                       | **Exit gate**                                                                                                                             |
|------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| Support personal ML research using the same datasets, experiments, and validation rules. | Feature/label objects; walk-forward training; baseline models; experiment tracking; model registry; out-of-sample predictions; model-to-factor conversion. | A model can be reproduced, compared with simple baselines, and evaluated through a trading strategy rather than prediction metrics alone. |

## M6 - LLM-Assisted Research

| **Goal**                                                                                               | **Key deliverables**                                                                                                                                                               | **Exit gate**                                                                                                        |
|--------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| Add natural-language research and control without giving the LLM authority over accounting or capital. | Tool gateway; context-aware assistant; explain/compare runs; source search; FactorSpec proposals; test generation; bounded variant creation; prompt/tool versioning and cost logs. | The assistant can improve a manual workflow while every action remains typed, visible, reversible, and reproducible. |

## M7 - Autonomous Paper Replication

| **Goal**                                                                         | **Key deliverables**                                                                                                                                                 | **Exit gate**                                                                                                           |
|----------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------|
| Automate a narrow, evidence-grounded research workflow before open-ended mining. | Source ranking; paper parsing; methodology extraction; data feasibility; sandboxed implementation; replication report; skeptic review; inventory candidate creation. | Given a selected paper, the system can reproduce or clearly reject the factor without silently changing its definition. |

## M8 - Automatic Mining and Strategy Factory

| **Goal**                                                                                     | **Key deliverables**                                                                                                                                                            | **Exit gate**                                                                                                                    |
|----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| Run bounded discovery campaigns and generate strategy candidates with full trial accounting. | Symbolic mining; factor mutation; learned-factor campaigns; strategy templates; search budgets; duplicate control; multiple-testing adjustment; standardized promotion reports. | Automated survivors beat random and simple baselines out of sample after costs and after accounting for the full search process. |

## M9 - Paper Trading and Controlled Live Path

| **Goal**                                                                   | **Key deliverables**                                                                                                                                                      | **Exit gate**                                                                                                               |
|----------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|
| Connect validated research to daily operation and tiny-capital deployment. | Scheduled refresh; signal generation; proposed orders; event-driven paper execution; reconciliation; strategy health; kill switches; IBKR/crypto adapters; approval mode. | One simple strategy operates reliably in paper mode and then with tiny capital, with no unexplained accounting differences. |

## M10 - Self-Improving Personal Quant Loop

| **Goal**                                                                                                        | **Key deliverables**                                                                                                                                | **Exit gate**                                                                                                                                            |
|-----------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Use live and paper evidence to create new research while preventing automatic overfitting of active strategies. | Degradation detection; live-vs-expected analysis; portfolio allocation; research journal; agent-created investigations; retirement recommendations. | The system turns operational evidence into reviewable research tasks and controlled portfolio actions without rewriting active strategies automatically. |

## 12.1 Milestone dependency view

```text
M0 Stable Demo
-> M1 Shared Research Spine
-> M2 Manual ETF Workbench
-> M3 Multi-Market Kernel
-> M4 Factor DSL and Inventory
-> M5 Model Laboratory
-> M6 LLM-Assisted Research
-> M7 Paper Replication
-> M8 Automatic Mining and Strategy Factory
-> M9 Paper / Controlled Live
-> M10 Self-Improving Loop
```

M3 and M4 can partially overlap after M2 is stable. M5 and M6 can also overlap once the research object model is mature. M7 should precede M8 because replication provides a bounded test of the research-agent architecture. M9 should not depend on M8; a simple manually validated strategy is sufficient to prove the deployment path.

# 13. Recommended Delivery Sequence

## 13.1 Immediate build order

1. Create the ResearchRun, dataset manifest, artifact, warning, and failure model.
2. Remove all silent fallback behavior and misleading factor names.
3. Implement raw snapshot -\> normalized dataset -\> validation report.
**4.** Define signal time, decision time, and execution time explicitly.
**5.** Implement cash, holdings, orders, fills, costs, and post-trade constraint checks.
**6.** Build the manual ETF data explorer, factor lab, strategy builder, and experiment comparison.
**7.** Create FactorSpec and StrategySpec as typed, versioned objects.
**8.** Only then add LLM tools that call these same operations.

## 13.2 First vertical slice

> **Recommended first complete product**
>
> US ETF monthly rotation and trend research: versioned data, manual factor creation, strategy builder, next-bar simulation, walk-forward comparison, saved experiment, and paper-ready signal output.

This vertical slice should use simple strategies because its purpose is to prove the research machinery, usability, and accounting. Complexity should enter only after the system can reliably show why a simple strategy behaves as it does.

## 13.3 First agentic vertical slice

> **Recommended first automated product**
>
> User selects one paper or repository -> the system extracts one factor -> produces a FactorSpec -> implements and tests it -> attempts replication -> generates a structured report -> adds an unapproved inventory candidate.

This is a better first agentic target than open-ended internet factor mining. It has a known source, a bounded objective, a clear expected methodology, and an inspectable success or failure result.

## 13.4 Features to postpone

- Generic social-media sentiment and broad RAG inside InsightQuant.
- Reinforcement-learning trading agents.
- Intraday and order-book strategy support.
- Fully autonomous live capital allocation.
- Large collections of weak technical indicators.
- Complex compliance or institutional workflow screens.
- Multiple overlapping event-driven engines.
- Distributed data infrastructure before a single-machine workflow becomes a bottleneck.

# 14. Success Metrics

Early product metrics should measure research quality and usability before measuring profitability. Profitability matters only after a stable paper/live history exists.

| **Category**            | **Metric**                                                                                        | **Target direction**                              |
|-------------------------|---------------------------------------------------------------------------------------------------|---------------------------------------------------|
| Reproducibility         | Percentage of runs reproduced exactly from stored manifests.                                      | Toward 100% for deterministic runs.               |
| Reliability             | Unexplained accounting or reconciliation differences.                                             | Toward zero.                                      |
| Usability               | Median time from hypothesis to first valid backtest.                                              | Declining without hiding assumptions.             |
| Manual capability       | Percentage of core research workflows possible without writing application code.                  | Increasing.                                       |
| Automation transparency | Percentage of agent actions represented as typed, logged operations.                              | Toward 100%.                                      |
| Inventory quality       | Factors with complete source, timing, tests, diagnostics, and status.                             | Increasing quality, not merely count.             |
| Research discipline     | Candidate trials with recorded search budget and rejection reason.                                | Toward 100%.                                      |
| Validation yield        | Share of generated candidates surviving each gate.                                                | Low and explainable; high survival is suspicious. |
| Paper realism           | Difference between validated simulation assumptions and observed paper costs/fills.               | Narrowing.                                        |
| Strategy health         | Time to detect data, execution, or performance degradation.                                       | Declining.                                        |
| Economic outcome        | Net risk-adjusted returns, drawdown, capacity, and diversification after sufficient live history. | Improving with controlled risk.                   |

# 15. Major Risks and Guardrails

| **Risk**                  | **Failure mode**                                                                 | **Guardrail**                                                                                                                             |
|---------------------------|----------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| Backtest overfitting      | Automation tries many candidates and selects noise.                              | Record all trials; walk-forward and holdout tests; search-budget limits; PBO/Deflated Sharpe or comparable adjustments; simple baselines. |
| Data leakage              | Future or revised data enters signals or labels.                                 | Point-in-time timestamps; availability dates; purging/embargo where needed; timing tests; immutable snapshots.                            |
| Market abstraction errors | One model ignores futures rolls or crypto funding.                               | Market-specific instrument and ledger adapters with reconciliation tests.                                                                 |
| LLM hallucination         | Model invents formulas, sources, fields, or conclusions.                         | Source-linked structured extraction; schema validation; sandboxed code; deterministic tests; no direct approval.                          |
| Automation opacity        | User cannot understand why a candidate exists or was selected.                   | Complete campaign trace, candidate list, rejection reasons, tool calls, parameter diffs, and open-in-workbench.                           |
| False complexity          | Advanced models look impressive but add no economic value.                       | Mandatory simple baselines, ablation tests, cost evaluation, and portfolio-level benefit requirement.                                     |
| Operational fragility     | Paper/live system diverges from research assumptions.                            | Shared event semantics, daily reconciliation, data health, restart recovery, kill switches, and small-capital progression.                |
| Scope explosion           | RAG, social data, live trading, ML, and multi-market work dilute the foundation. | Milestone gates; InsightRAG boundary; one vertical slice at a time; explicit postponed list.                                              |
| Vendor dependency         | Provider revisions, outages, or API changes invalidate data or operation.        | Raw snapshots, provider metadata, adapter tests, replaceable interfaces, and multiple sources only when justified.                        |
| Personal capital risk     | Automation scales or trades beyond intended limits.                              | Separate research and capital permissions; manual promotion; hard limits; no automatic scaling; emergency stop.                           |

# 16. Technology and Research References

The following resources are reference points, not a command to adopt every framework. InsightQuant should study their architecture and reuse mature components only where they accelerate the personal platform without fragmenting its core.

**[R1] Qlib.** AI-oriented quantitative research platform covering data, model training, backtesting, and investment workflows. [Source](https://github.com/microsoft/qlib)

**[R2] R&D-Agent-Quant.** Multi-agent framework for data-centric factor and model co-optimization. [Source](https://www.microsoft.com/en-us/research/publication/rd-agent-quant-a-multi-agent-framework-for-data-centric-factors-and-model-joint-optimization/)

**[R3] NautilusTrader documentation.** Event-driven, multi-asset and multi-venue engine with shared backtest/live strategy semantics. [Source](https://nautilustrader.io/docs/latest/)

**[R4] NautilusTrader live concepts.** Describes running the same actors, strategies, and execution algorithms in backtest and live nodes. [Source](https://nautilustrader.io/docs/latest/concepts/live/)

**[R5] QuantConnect LEAN.** Open-source multi-asset research, backtesting, and live trading engine. [Source](https://www.quantconnect.com/docs/v2/lean-engine)

**[R6] DuckDB Parquet documentation.** Direct analytical queries over Parquet with column and filter pushdown. [Source](https://duckdb.org/docs/current/data/parquet/overview)

**[R7] Polars lazy optimizations.** Lazy query planning and optimization for data and factor transformations. [Source](https://docs.pola.rs/user-guide/lazy/optimizations/)

**[R8] MLflow Tracking and Model Registry.** Experiment runs, artifacts, model lineage, versioning, and registry APIs. [Source](https://mlflow.org/docs/latest/tracking)

**[R9] CCXT manual.** Unified crypto exchange interfaces with exchange-specific parameters, funding, open interest, orders, and venue metadata. [Source](https://github.com/ccxt/ccxt/wiki/manual)

**[R10] Kenneth French Data Library.** Reference factor datasets, construction details, and historical archives. [Source](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)

**[R11] AQR Data Sets.** Research-linked datasets across factors, styles, and asset classes. [Source](https://www.aqr.com/Insights/Datasets)

**[R12] Open Source Asset Pricing.** Code and data for replicating a large library of cross-sectional predictors. [Source](https://www.openassetpricing.com/)

**[R13] The Probability of Backtest Overfitting.** Framework for estimating selection overfitting in investment simulations. [Source](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253)

**[R14] The Deflated Sharpe Ratio.** Adjusts performance significance for selection bias and non-normal returns. [Source](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551)

*Sources reviewed 22 July 2026. Tool and framework capabilities change over time; implementation decisions should be revalidated when each milestone begins.*

# Appendix A. Current-State Gap Map

The present implementation provides useful scaffolding: a React/FastAPI/Celery/PostgreSQL application, data/factor/strategy/backtest layers, registries, metrics, and an initial UI. The current audit also identifies gaps that directly map to the roadmap.

| **Current gap**                                                                          | **Roadmap response**                                                                       |
|------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| Yahoo-only data, hard-coded current membership, weak validation, mutable cache           | M1 dataset manifests and artifacts; M2 credible ETF data workflow; M3 market adapters.     |
| Fundamental-style factors use price/volume proxies                                       | M0 disable misleading names; M4 explicit source and data dependency in FactorSpec.         |
| Strategies calculate factors internally and signals are not persisted                    | M1 experiment artifacts; M4 independent factor objects and signal lineage.                 |
| Signal and execution both use current close                                              | M2 explicit decision/execution timing and next-bar tests.                                  |
| Target-weight simulation lacks holdings/cash ledger                                      | M2 portfolio ledger; M3 market-specific accounting.                                        |
| Constraints are clipped and then renormalized, potentially violating caps                | M2 post-construction and post-trade constraint validation.                                 |
| Synthetic fallback and silent skipped factors                                            | M0 structured failure and explicit synthetic-test mode.                                    |
| Celery task results are disconnected from BacktestRun persistence                        | M1 atomic ResearchRun lifecycle and artifact references.                                   |
| Frontend workflow does not reliably carry submitted parameters through execution         | M0 API alignment; M2 complete manual vertical slice.                                       |
| Tests focus on types and shapes rather than timing, validity, and end-to-end persistence | M1 contract tests; M2 timing/accounting tests; M3 market mechanics; M4 factor diagnostics. |
| No model laboratory, factor mining, or LLM orchestration                                 | M5 model lab; M6 assisted control; M7 replication; M8 mining and strategy factory.         |

# Appendix B. Final Product Statement

> **InsightQuant**
>
> A personal multi-market quantitative research and trading platform that combines an easy, dynamic, and stable manual workbench with assisted and autonomous factor discovery, model training, strategy generation, robust backtesting, and controlled deployment. Human and automated workflows use the same reproducible data, research, portfolio, and risk infrastructure.

> Manual when you want control.
> Assisted when you want leverage.
> Automated when the task is scalable.
> Always reproducible.
> Always inspectable.
> Capital always remains deliberately controlled.
