"""Strategy service layer."""

from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.schemas import StrategyResponse, StrategyCreate
from app.core.models import Strategy as StrategyModel
from strategies.registry import StrategyRegistry


class StrategyService:
    """Service for strategy execution and management."""

    @staticmethod
    async def list_strategies(db: AsyncSession) -> List[StrategyResponse]:
        """List all available strategies from database."""
        result = await db.execute(select(StrategyModel))
        strategies = result.scalars().all()
        return [StrategyResponse.model_validate(s) for s in strategies]

    @staticmethod
    async def get_strategy(db: AsyncSession, strategy_id: int) -> Optional[StrategyResponse]:
        """Get a strategy by ID."""
        result = await db.execute(select(StrategyModel).where(StrategyModel.id == strategy_id))
        strategy = result.scalar_one_or_none()
        if strategy:
            return StrategyResponse.model_validate(strategy)
        return None

    @staticmethod
    async def create_strategy(db: AsyncSession, strategy_data: StrategyCreate) -> StrategyResponse:
        """Create a new strategy in the database."""
        strategy = StrategyModel(**strategy_data.model_dump())
        db.add(strategy)
        await db.commit()
        await db.refresh(strategy)
        return StrategyResponse.model_validate(strategy)

    @staticmethod
    async def delete_strategy(db: AsyncSession, strategy_id: int) -> bool:
        """Delete a strategy from the database."""
        result = await db.execute(select(StrategyModel).where(StrategyModel.id == strategy_id))
        strategy = result.scalar_one_or_none()
        if strategy:
            await db.delete(strategy)
            await db.commit()
            return True
        return False

    @staticmethod
    def list_available_strategies() -> dict:
        """List all available strategy implementations."""
        return StrategyRegistry.list_strategies()

    @staticmethod
    def get_strategy_instance(strategy_name: str, **kwargs):
        """Get a strategy instance by name."""
        return StrategyRegistry.get_strategy(strategy_name, **kwargs)
