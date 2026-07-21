"""Data API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from typing import List

from app.core.dependencies import get_current_user
from app.services.data_service import DataService

router = APIRouter()
data_service = DataService()


@router.get("/data/universe/{name}")
async def get_universe(
    name: str,
    current_user: str = Depends(get_current_user),
):
    """Get universe constituents."""
    try:
        tickers = data_service.load_universe(name)
        return {
            "universe": name,
            "constituents": tickers,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load universe: {str(e)}")


@router.post("/data/load")
async def load_data(
    tickers: List[str],
    start: str,
    end: str,
    current_user: str = Depends(get_current_user),
):
    """Load market data for given tickers."""
    try:
        data = data_service.load_prices(tickers, start, end)
        return {
            "status": "loaded",
            "records": len(data),
            "tickers": tickers,
            "start": start,
            "end": end,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load data: {str(e)}")
