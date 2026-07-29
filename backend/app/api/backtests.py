"""Backtest API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import BacktestCreate, BacktestResponse
from app.core.database import get_db
from app.services.backtest_service import BacktestService

router = APIRouter()
ARTIFACT_NAMES = {
    "portfolio_value",
    "cash",
    "holdings",
    "orders",
    "rejected_orders",
    "fills",
    "factor_values",
    "target_weights",
    "constraints",
}


@router.get("/backtests")
async def list_backtests(
    db: AsyncSession = Depends(get_db),
):
    """List all backtest runs."""
    backtests = await BacktestService.list_backtests(db)
    return {
        "backtests": [
            BacktestResponse.model_validate(backtest).model_dump()
            for backtest in backtests
        ]
    }


@router.get("/backtests/{backtest_id}")
async def get_backtest(
    backtest_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get backtest status and results."""
    backtest = await BacktestService.get_backtest(db, backtest_id)
    if not backtest:
        raise HTTPException(status_code=404, detail="Backtest not found")
    return BacktestResponse.model_validate(backtest)


@router.post("/backtests")
async def create_backtest(
    backtest_data: BacktestCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new backtest run."""
    try:
        backtest = await BacktestService.create_backtest(
            db,
            strategy_id=backtest_data.strategy_id,
            dataset_id=backtest_data.dataset_id,
            parameters=backtest_data.parameters,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return BacktestResponse.model_validate(backtest)


@router.get("/backtests/{backtest_id}/artifacts")
async def get_backtest_artifact_summary(
    backtest_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Return artifact names and counts without transferring their contents."""

    artifacts = await BacktestService.get_artifact_summary(db, backtest_id)
    if artifacts is None:
        raise HTTPException(status_code=404, detail="Backtest not found")
    return {"id": backtest_id, "artifacts": artifacts}


@router.get("/backtests/{backtest_id}/artifacts/{artifact_name}")
async def get_backtest_artifact(
    backtest_id: int,
    artifact_name: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve one named ledger artifact on demand."""

    if artifact_name not in ARTIFACT_NAMES:
        raise HTTPException(status_code=404, detail="Unknown backtest artifact")
    artifact = await BacktestService.get_artifact(db, backtest_id, artifact_name)
    if artifact is None:
        raise HTTPException(status_code=404, detail="Backtest artifact not found")
    return {"id": backtest_id, "artifact": artifact_name, "data": artifact}
