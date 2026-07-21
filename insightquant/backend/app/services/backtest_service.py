"""Backtest service layer."""

from typing import Optional, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.schemas import BacktestResponse, BacktestCreate
from app.core.models import BacktestRun
from app.workers.tasks import run_backtest_task


class BacktestService:
    """Service for backtest execution and management."""

    @staticmethod
    async def list_backtests(db: AsyncSession) -> list:
        """List all backtest runs."""
        result = await db.execute(select(BacktestRun))
        backtests = result.scalars().all()
        return [BacktestResponse.model_validate(b) for b in backtests]

    @staticmethod
    async def get_backtest(db: AsyncSession, backtest_id: int) -> Optional[BacktestResponse]:
        """Get a backtest by ID."""
        result = await db.execute(select(BacktestRun).where(BacktestRun.id == backtest_id))
        backtest = result.scalar_one_or_none()
        if backtest:
            return BacktestResponse.model_validate(backtest)
        return None

    @staticmethod
    async def create_backtest(db: AsyncSession, backtest_data: BacktestCreate) -> BacktestResponse:
        """Create a new backtest run."""
        backtest = BacktestRun(**backtest_data.model_dump())
        backtest.status = "pending"
        db.add(backtest)
        await db.commit()
        await db.refresh(backtest)
        return BacktestResponse.model_validate(backtest)

    @staticmethod
    def queue_backtest(strategy_id: int, parameters: dict) -> str:
        """Queue a backtest job."""
        task = run_backtest_task.delay(strategy_id, parameters)
        return task.id

    @staticmethod
    def get_backtest_status(task_id: str) -> dict:
        """Get backtest task status."""
        from app.workers.celery_app import celery_app

        task = celery_app.AsyncResult(task_id)
        return {
            "task_id": task_id,
            "status": task.status,
            "result": task.result if task.ready() else None,
        }
