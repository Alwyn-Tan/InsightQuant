"""Celery task for immutable-dataset backtest execution."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

import numpy as np
import pandas as pd

from app.core.database import async_session_factory, engine
from app.core.models import BacktestRun
from app.core.provenance import runtime_provenance
from app.workers.celery_app import celery_app
from app.workers.run_errors import backtest_failure_details
from backtest.engine import VectorizedBacktest
from data.run_artifacts import RunArtifactStore
from data.service import DataService
from strategies.registry import StrategyRegistry

_ARTIFACT_NAMES = (
    "portfolio_value",
    "cash",
    "holdings",
    "orders",
    "rejected_orders",
    "fills",
    "factor_values",
    "target_weights",
    "constraints",
)


@celery_app.task(bind=True)
def run_backtest_task(
    self,
    *,
    backtest_run_id: int,
) -> dict[str, object]:
    """Run one persisted v0.1 research backtest without fallback data."""

    self.update_state(state="PROGRESS", meta={"progress": 0})
    return asyncio.run(
        _run_backtest(
            task=self,
            backtest_run_id=backtest_run_id,
        )
    )


async def _run_backtest(
    *,
    task: Any,
    backtest_run_id: int,
) -> dict[str, object]:
    """Execute and persist a backtest lifecycle for the Celery entry point."""

    stage = "configuration_load"
    try:
        async with async_session_factory() as db:
            run = await db.get(BacktestRun, backtest_run_id)
            if run is None:
                raise ValueError(f"Backtest run not found: {backtest_run_id}")
            run_parameters = run.parameters
            if not isinstance(run_parameters, dict):
                raise ValueError("Persisted backtest run has no executable configuration")
            dataset_id = run.dataset_id
            if not isinstance(dataset_id, str):
                raise ValueError("Persisted backtest run is missing dataset_id")
            strategy_name = run_parameters.get("strategy_name")
            strategy_parameters = run_parameters.get("strategy_parameters")
            if not isinstance(strategy_name, str) or not isinstance(strategy_parameters, dict):
                strategy_provenance = (
                    run.provenance.get("strategy", {}) if isinstance(run.provenance, dict) else {}
                )
                strategy_name = strategy_name or strategy_provenance.get("name")
                strategy_parameters = strategy_provenance.get("parameters")
            if not isinstance(strategy_name, str) or not isinstance(strategy_parameters, dict):
                raise ValueError("Persisted backtest run has no frozen strategy configuration")

            run.status = "running"
            run.started_at = datetime.now(UTC)
            await db.commit()
            task.update_state(state="PROGRESS", meta={"progress": 10})

            manifest = DataService().load_dataset_manifest(dataset_id)
            prices = DataService().load_dataset(dataset_id)
            task.update_state(state="PROGRESS", meta={"progress": 30})

            stage = "strategy_load"
            strategy = StrategyRegistry.get_strategy(
                strategy_name,
                **strategy_parameters,
            )
            task.update_state(state="PROGRESS", meta={"progress": 50})

            stage = "simulation"
            result = VectorizedBacktest(
                prices=prices,
                strategy=strategy,
                rebalancing=str(run_parameters["rebalancing"]),
                transaction_costs=float(run_parameters["transaction_costs"]),
                slippage_bps=float(run_parameters.get("slippage_bps", 5.0)),
                initial_capital=float(run_parameters["initial_capital"]),
            ).run()
            task.update_state(state="PROGRESS", meta={"progress": 80})

            stage = "artifact_serialization"
            artifacts = {name: _serialize_artifact(result[name]) for name in _ARTIFACT_NAMES}
            run.artifacts = RunArtifactStore().write_artifacts(backtest_run_id, artifacts)
            run.results = {
                "strategy": strategy.name,
                "dataset_display_name": manifest.display_name,
                "start_date": manifest.coverage_start.isoformat(),
                "end_date": manifest.coverage_end.isoformat(),
                "metrics": _json_safe(result["metrics"]),
                "timing": _json_safe(result["timing"]),
                "reconciliation": _json_safe(result["reconciliation"]),
                "output_label": result["output_label"],
            }
            run.provenance = {
                **(run.provenance or {}),
                "worker": runtime_provenance(),
            }
            run.status = "completed"
            run.completed_at = datetime.now(UTC)
            await db.commit()
            task.update_state(state="PROGRESS", meta={"progress": 100})
            return {"id": run.id, "status": run.status, "metrics": run.results["metrics"]}
    except Exception as error:
        await _mark_failed(backtest_run_id, error, stage=stage)
        raise
    finally:
        await engine.dispose()


async def _mark_failed(backtest_run_id: int, error: Exception, *, stage: str) -> None:
    """Persist a structured failure without replacing a completed run."""

    async with async_session_factory() as db:
        run = await db.get(BacktestRun, backtest_run_id)
        if run is None or run.status == "completed":
            return
        run.status = "failed"
        run.completed_at = datetime.now(UTC)
        run.error_message = str(error)
        run.error_details = backtest_failure_details(error, stage=stage)
        await db.commit()


def _serialize_artifact(value: object) -> object:
    """Convert pandas backtest outputs into strict JSON-compatible artifacts."""

    if isinstance(value, pd.Series):
        return {str(index): _json_safe(item) for index, item in value.items()}
    if isinstance(value, pd.DataFrame):
        if value.index.nlevels == 1 and not isinstance(value.index, pd.RangeIndex):
            return {
                str(index): {str(column): _json_safe(item) for column, item in row.items()}
                for index, row in value.iterrows()
            }
        return [
            {str(column): _json_safe(item) for column, item in row.items()}
            for row in value.to_dict(orient="records")
        ]
    return _json_safe(value)


def _json_safe(value: object) -> object:
    """Recursively convert pandas and NumPy scalars without allowing NaN JSON."""

    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, np.generic):
        return _json_safe(value.item())
    if isinstance(value, float):
        return value if np.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    is_missing = pd.isna(value)
    if isinstance(is_missing, (bool, np.bool_)) and is_missing:
        return None
    return value
