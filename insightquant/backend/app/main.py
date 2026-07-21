"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import factors, strategies, backtests, data, compliance
from app.core.config import settings

app = FastAPI(
    title="InsightQuant API",
    description="Quantitative Research & Backtesting Platform",
    version="0.1.0",
    docs_url="/api/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/api/redoc" if settings.ENVIRONMENT == "development" else None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(factors.router, prefix="/api/v1", tags=["factors"])
app.include_router(strategies.router, prefix="/api/v1", tags=["strategies"])
app.include_router(backtests.router, prefix="/api/v1", tags=["backtests"])
app.include_router(data.router, prefix="/api/v1", tags=["data"])
app.include_router(compliance.router, prefix="/api/v1", tags=["compliance"])


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "InsightQuant API",
        "version": "0.1.0",
        "docs": "/api/docs",
    }
