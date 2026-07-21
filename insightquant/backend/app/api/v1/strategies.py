"""Strategy API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.schemas import StrategyResponse, StrategyCreate
from app.services.strategy_service import StrategyService

router = APIRouter()


@router.get("/strategies")
async def list_strategies(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """List all available strategies."""
    strategies = await StrategyService.list_strategies(db)
    return {"strategies": [s.model_dump() for s in strategies]}


@router.get("/strategies/available")
async def list_available_strategies(
    current_user: str = Depends(get_current_user),
):
    """List all available strategy implementations."""
    strategies = StrategyService.list_available_strategies()
    return {"strategies": strategies}


@router.get("/strategies/{strategy_id}")
async def get_strategy(
    strategy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Get a strategy by ID."""
    strategy = await StrategyService.get_strategy(db, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.post("/strategies")
async def create_strategy(
    strategy_data: StrategyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Create a new strategy."""
    strategy = await StrategyService.create_strategy(db, strategy_data)
    return strategy


@router.delete("/strategies/{strategy_id}")
async def delete_strategy(
    strategy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Delete a strategy."""
    success = await StrategyService.delete_strategy(db, strategy_id)
    if not success:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return {"message": "Strategy deleted successfully"}


@router.post("/strategies/{name}/backtest")
async def run_backtest(
    name: str,
    current_user: str = Depends(get_current_user),
):
    """Queue a backtest job for a strategy."""
    try:
        task_id = StrategyService.queue_backtest(strategy_id=0, parameters={"strategy_name": name})
        return {
            "strategy": name,
            "status": "queued",
            "task_id": task_id,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to queue backtest: {str(e)}")
