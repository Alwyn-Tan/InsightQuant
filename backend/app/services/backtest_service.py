"""Backtest service layer."""

from copy import deepcopy
from datetime import UTC, datetime
from math import isfinite
from uuid import uuid4

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import BacktestRun, Strategy
from app.core.provenance import canonical_checksum, runtime_provenance
from app.workers.celery_app import celery_app
from data.run_artifacts import RunArtifactStore
from data.service import DataService
from strategies.registry import StrategyRegistry


class BacktestService:
    """Service for backtest execution and management."""

    @staticmethod
    async def list_backtests(db: AsyncSession) -> list[BacktestRun]:
        """List all backtest runs."""
        result = await db.execute(select(BacktestRun).order_by(desc(BacktestRun.id)))
        backtests = result.scalars().all()
        return list(backtests)

    @staticmethod
    async def get_backtest(db: AsyncSession, backtest_id: int) -> BacktestRun | None:
        """Get a backtest by ID."""
        result = await db.execute(select(BacktestRun).where(BacktestRun.id == backtest_id))
        backtest = result.scalar_one_or_none()
        return backtest

    @staticmethod
    async def get_artifact_summary(
        db: AsyncSession, backtest_id: int
    ) -> dict[str, dict[str, int | str]] | None:
        """Return lightweight artifact metadata without loading artifact payloads into responses."""

        backtest = await db.get(BacktestRun, backtest_id)
        if backtest is None:
            return None
        artifacts = backtest.artifacts or {}
        summary: dict[str, dict[str, int | str]] = {}
        for name, value in artifacts.items():
            if RunArtifactStore.is_file_reference(value):
                summary[name] = {
                    "count": int(value.get("count", 0)),
                    "storage": "file",
                    "byte_size": int(value.get("byte_size", 0)),
                }
            elif isinstance(value, (dict, list)):
                summary[name] = {"count": len(value), "storage": "database"}
        return summary

    @staticmethod
    async def get_artifact(db: AsyncSession, backtest_id: int, artifact_name: str) -> object | None:
        """Load one named durable artifact for a completed research run."""

        backtest = await db.get(BacktestRun, backtest_id)
        if backtest is None:
            return None
        artifacts = backtest.artifacts or {}
        artifact = artifacts.get(artifact_name)
        if isinstance(artifact, dict) and RunArtifactStore.is_file_reference(artifact):
            return RunArtifactStore().read_artifact(artifact)
        return artifact

    @staticmethod
    async def create_backtest(
        db: AsyncSession,
        *,
        strategy_id: int,
        dataset_id: str,
        parameters: dict,
    ) -> BacktestRun:
        """Validate, persist, and queue a reproducible immutable-dataset run."""

        dataset_manifest = DataService().load_dataset_manifest(dataset_id)
        strategy = await db.get(Strategy, strategy_id)
        if strategy is None:
            raise ValueError("Persisted strategy not found")
        if not StrategyRegistry.is_supported(strategy.name):
            raise ValueError(f"Strategy is not supported in v0.1: {strategy.name}")
        resolved_parameters = BacktestService._resolve_parameters(parameters, strategy)
        run_configuration = {
            "dataset_id": dataset_manifest.dataset_id,
            "strategy": {
                "id": strategy.id,
                "name": strategy.name,
                "parameters": strategy.parameters or {},
                "rebalancing_frequency": strategy.rebalancing_frequency,
            },
            "execution": resolved_parameters,
        }
        backtest = BacktestRun(
            strategy_id=strategy_id,
            dataset_id=dataset_id,
            parameters=resolved_parameters,
            config_checksum=canonical_checksum(run_configuration),
            provenance={
                "submission": runtime_provenance(),
                "dataset": {
                    "dataset_id": dataset_manifest.dataset_id,
                    "normalized_artifact_sha256": dataset_manifest.normalized_artifact.sha256,
                    "validation_artifact_sha256": dataset_manifest.validation_artifact.sha256,
                },
                "strategy": run_configuration["strategy"],
            },
        )
        backtest.status = "pending"
        db.add(backtest)
        await db.commit()
        await db.refresh(backtest)

        celery_task_id = str(uuid4())
        backtest.celery_task_id = celery_task_id
        backtest.status = "queued"
        await db.commit()
        await db.refresh(backtest)

        try:
            celery_app.send_task(
                "app.workers.tasks.run_backtest_task",
                kwargs={"backtest_run_id": backtest.id},
                task_id=celery_task_id,
            )
        except Exception as error:
            backtest.status = "failed"
            backtest.error_message = f"Could not queue backtest: {error}"
            backtest.error_details = BacktestService._failure_details(error, stage="queue")
            await db.commit()
            await db.refresh(backtest)
        return backtest

    @staticmethod
    def _resolve_parameters(parameters: dict, strategy: Strategy) -> dict[str, object]:
        """Freeze the complete executable strategy and execution configuration."""

        resolved = deepcopy(parameters)
        try:
            initial_capital = float(resolved.get("initial_capital", 1_000_000))
            transaction_costs = float(resolved.get("transaction_costs", 0.001))
            slippage_bps = float(resolved.get("slippage_bps", 5.0))
        except (TypeError, ValueError) as error:
            raise ValueError(
                "initial_capital, transaction_costs, and slippage_bps must be numeric"
            ) from error
        if not isfinite(initial_capital) or initial_capital <= 0:
            raise ValueError("initial_capital must be greater than zero")
        if not isfinite(transaction_costs) or not 0 <= transaction_costs < 1:
            raise ValueError("transaction_costs must be between 0 and 1")
        if not isfinite(slippage_bps) or slippage_bps < 0:
            raise ValueError("slippage_bps must be greater than or equal to zero")

        rebalancing = str(resolved.get("rebalancing", strategy.rebalancing_frequency or "monthly"))
        if rebalancing not in {"daily", "weekly", "monthly", "quarterly"}:
            raise ValueError("rebalancing must be daily, weekly, monthly, or quarterly")

        resolved.update(
            {
                "strategy_name": strategy.name,
                "strategy_parameters": deepcopy(strategy.parameters or {}),
                "initial_capital": initial_capital,
                "transaction_costs": transaction_costs,
                "slippage_bps": slippage_bps,
                "rebalancing": rebalancing,
            }
        )
        return resolved

    @staticmethod
    def _failure_details(error: Exception, *, stage: str) -> dict[str, str]:
        """Provide a stable error shape for queue-submission failures."""

        return {
            "code": "QUEUE_SUBMISSION_FAILED",
            "message": str(error),
            "stage": stage,
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "cause_type": type(error).__name__,
        }
