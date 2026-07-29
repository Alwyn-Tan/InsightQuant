"""Pydantic request and response contracts for the HTTP API."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# v0.1 factor catalog schema
class FactorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    description: str | None = None
    parameters: dict[str, Any] | None = None
    created_at: datetime

# v0.1 strategy catalog schema
class StrategyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None
    parameters: dict[str, Any] | None = None
    rebalancing_frequency: str | None = "monthly"
    created_at: datetime

# Backtest schemas
class BacktestBase(BaseModel):
    strategy_id: int
    dataset_id: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class BacktestCreate(BacktestBase):
    pass


class BacktestResponse(BacktestBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    results: dict[str, Any] | None = None
    error_message: str | None = None
    error_details: dict[str, Any] | None = None
    config_checksum: str | None = None
    provenance: dict[str, Any] | None = None
    celery_task_id: str | None = None
