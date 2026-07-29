"""Strategy service layer."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import Strategy as StrategyModel
from strategies.registry import StrategyRegistry


class StrategyService:
    """Service for strategy execution and management."""

    @staticmethod
    async def list_strategies(db: AsyncSession) -> list[StrategyModel]:
        """List only persisted strategies executable by the v0.1 registry."""

        result = await db.execute(
            select(StrategyModel).where(StrategyModel.name.in_(StrategyRegistry.supported_names()))
        )
        strategies = result.scalars().all()
        return list(strategies)
