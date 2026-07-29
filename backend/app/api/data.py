"""Data API endpoints."""

from fastapi import APIRouter, HTTPException, Query

from app.services.data_service import DataService
from data.catalog import DatasetCatalogError

router = APIRouter()
data_service = DataService()


@router.get("/data/datasets")
async def list_datasets():
    """List verified immutable datasets available for backtest submission."""

    return {"datasets": data_service.list_datasets()}


@router.get("/data/datasets/{dataset_id}/instruments/{instrument_id}")
async def get_dataset_instrument_bars(
    dataset_id: str,
    instrument_id: str,
    limit: int = Query(default=252, ge=30, le=1000),
):
    """Return bounded canonical OHLCV bars for one verified dataset instrument."""

    try:
        return data_service.get_dataset_instrument_bars(dataset_id, instrument_id, limit)
    except DatasetCatalogError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
