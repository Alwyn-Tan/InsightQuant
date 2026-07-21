"""Backtest API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.schemas import BacktestResponse, BacktestCreate
from app.services.backtest_service import BacktestService

router = APIRouter()


@router.get("/backtests")
async def list_backtests(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """List all backtest runs."""
    backtests = await BacktestService.list_backtests(db)
    return {"backtests": [b.model_dump() for b in backtests]}


@router.get("/backtests/{backtest_id}")
async def get_backtest(
    backtest_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Get backtest status and results."""
    backtest = await BacktestService.get_backtest(db, backtest_id)
    if not backtest:
        raise HTTPException(status_code=404, detail="Backtest not found")
    return backtest


@router.post("/backtests")
async def create_backtest(
    backtest_data: BacktestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Create a new backtest run."""
    backtest = await BacktestService.create_backtest(db, backtest_data)
    return backtest


@router.get("/backtests/{backtest_id}/metrics")
async def get_backtest_metrics(
    backtest_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Get detailed backtest metrics."""
    backtest = await BacktestService.get_backtest(db, backtest_id)
    if not backtest:
        raise HTTPException(status_code=404, detail="Backtest not found")
    return {
        "id": backtest_id,
        "metrics": backtest.results or {},
    }


@router.get("/backtests/tasks/{task_id}/status")
async def get_backtest_task_status(
    task_id: str,
    current_user: str = Depends(get_current_user),
):
    """Get backtest task status from Celery."""
    return BacktestService.get_backtest_status(task_id)
