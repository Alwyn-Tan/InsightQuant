"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import backtests, data, factors, strategies
from app.core.config import settings
from app.migrations import migrate_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure the application schema exists before accepting requests."""

    await migrate_database()
    yield

app = FastAPI(
    title="InsightQuant API",
    description="Quantitative Research & Backtesting Platform",
    version="0.1.0",
    docs_url="/api/docs" if settings.environment == "development" else None,
    redoc_url="/api/redoc" if settings.environment == "development" else None,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(factors.router, prefix="/api", tags=["factors"])
app.include_router(strategies.router, prefix="/api", tags=["strategies"])
app.include_router(backtests.router, prefix="/api", tags=["backtests"])
app.include_router(data.router, prefix="/api", tags=["data"])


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
