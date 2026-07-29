"""Factor service layer."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import Factor as FactorModel
from factors.registry import FactorRegistry


class FactorService:
    """Service for factor computation and management."""

    @staticmethod
    async def list_factors(db: AsyncSession) -> list[FactorModel]:
        """List only persisted factors executable by the v0.1 registry."""

        result = await db.execute(
            select(FactorModel).where(FactorModel.name.in_(FactorRegistry.supported_names()))
        )
        factors = result.scalars().all()
        return list(factors)
