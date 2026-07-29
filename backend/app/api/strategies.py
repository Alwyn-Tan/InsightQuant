"""Strategy catalog API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import StrategyResponse
from app.core.database import get_db
from app.services.strategy_service import StrategyService

router = APIRouter()


@router.get("/strategies")
async def list_strategies(db: AsyncSession = Depends(get_db)):
    """List the fixed v0.1 strategy catalog."""

    strategies = await StrategyService.list_strategies(db)
    return {
        "strategies": [
            StrategyResponse.model_validate(strategy).model_dump()
            for strategy in strategies
        ]
    }
