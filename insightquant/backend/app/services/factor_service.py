"""Factor service layer."""

from typing import List, Optional, Dict, Any
import pandas as pd

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.schemas import FactorResponse, FactorCreate
from app.core.models import Factor as FactorModel
from factors.registry import FactorRegistry
from factors.base import Factor


class FactorService:
    """Service for factor computation and management."""

    @staticmethod
    async def list_factors(db: AsyncSession) -> List[FactorResponse]:
        """List all available factors from database."""
        result = await db.execute(select(FactorModel))
        factors = result.scalars().all()
        return [FactorResponse.model_validate(f) for f in factors]

    @staticmethod
    async def get_factor(db: AsyncSession, factor_id: int) -> Optional[FactorResponse]:
        """Get a factor by ID."""
        result = await db.execute(select(FactorModel).where(FactorModel.id == factor_id))
        factor = result.scalar_one_or_none()
        if factor:
            return FactorResponse.model_validate(factor)
        return None

    @staticmethod
    async def create_factor(db: AsyncSession, factor_data: FactorCreate) -> FactorResponse:
        """Create a new factor in the database."""
        factor = FactorModel(**factor_data.model_dump())
        db.add(factor)
        await db.commit()
        await db.refresh(factor)
        return FactorResponse.model_validate(factor)

    @staticmethod
    async def delete_factor(db: AsyncSession, factor_id: int) -> bool:
        """Delete a factor from the database."""
        result = await db.execute(select(FactorModel).where(FactorModel.id == factor_id))
        factor = result.scalar_one_or_none()
        if factor:
            await db.delete(factor)
            await db.commit()
            return True
        return False

    @staticmethod
    def list_available_factors() -> Dict[str, str]:
        """List all available factor implementations."""
        return FactorRegistry.list_factors()

    @staticmethod
    def compute_factor(factor_name: str, data: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """
        Compute a factor's values.

        Parameters
        ----------
        factor_name : str
            Name of the factor to compute.
        data : pd.DataFrame
            MultiIndex [date, ticker] with OHLCV columns.
        **kwargs
            Additional parameters for factor computation.

        Returns
        -------
        pd.DataFrame
            DataFrame with factor values.
        """
        factor = FactorRegistry.get_factor(factor_name, **kwargs)
        return factor.compute(data)

    @staticmethod
    def get_factor_instance(factor_name: str, **kwargs) -> Factor:
        """Get a factor instance by name."""
        return FactorRegistry.get_factor(factor_name, **kwargs)
