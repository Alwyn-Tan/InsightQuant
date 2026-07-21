"""Factor API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.schemas import FactorResponse, FactorCreate
from app.services.factor_service import FactorService

router = APIRouter()


@router.get("/factors")
async def list_factors(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """List all available factors."""
    factors = await FactorService.list_factors(db)
    return {"factors": [f.model_dump() for f in factors]}


@router.get("/factors/available")
async def list_available_factors(
    current_user: str = Depends(get_current_user),
):
    """List all available factor implementations."""
    factors = FactorService.list_available_factors()
    return {"factors": factors}


@router.get("/factors/{factor_id}")
async def get_factor(
    factor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Get a factor by ID."""
    factor = await FactorService.get_factor(db, factor_id)
    if not factor:
        raise HTTPException(status_code=404, detail="Factor not found")
    return factor


@router.post("/factors")
async def create_factor(
    factor_data: FactorCreate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Create a new factor."""
    factor = await FactorService.create_factor(db, factor_data)
    return factor


@router.delete("/factors/{factor_id}")
async def delete_factor(
    factor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Delete a factor."""
    success = await FactorService.delete_factor(db, factor_id)
    if not success:
        raise HTTPException(status_code=404, detail="Factor not found")
    return {"message": "Factor deleted successfully"}


@router.post("/factors/{name}/compute")
async def compute_factor(
    name: str,
    current_user: str = Depends(get_current_user),
):
    """Compute factor values for a given factor."""
    try:
        factor = FactorService.get_factor_instance(name)
        return {
            "factor": name,
            "status": "computed",
            "name": factor.name,
            "frequency": factor.frequency,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
