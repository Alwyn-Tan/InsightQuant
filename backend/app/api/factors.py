"""Factor API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import FactorResponse
from app.core.database import get_db
from app.services.factor_service import FactorService

router = APIRouter()


@router.get("/factors")
async def list_factors(
    db: AsyncSession = Depends(get_db),
):
    """List all available factors."""
    factors = await FactorService.list_factors(db)
    return {"factors": [FactorResponse.model_validate(factor).model_dump() for factor in factors]}
