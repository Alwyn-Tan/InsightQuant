"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel


# Factor schemas
class FactorBase(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None


class FactorCreate(FactorBase):
    pass


class FactorResponse(FactorBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Strategy schemas
class StrategyBase(BaseModel):
    name: str
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    rebalancing_frequency: Optional[str] = "monthly"


class StrategyCreate(StrategyBase):
    pass


class StrategyResponse(StrategyBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Backtest schemas
class BacktestBase(BaseModel):
    strategy_id: int
    parameters: Optional[Dict[str, Any]] = None


class BacktestCreate(BacktestBase):
    pass


class BacktestResponse(BacktestBase):
    id: int
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


# Compliance schemas
class AuditRecord(BaseModel):
    id: int
    timestamp: datetime
    event_type: str
    strategy_id: Optional[int] = None
    details: Optional[Dict[str, Any]] = None
    user_id: Optional[str] = None

    class Config:
        from_attributes = True


class ComplianceReport(BaseModel):
    period: str
    total_trades: int
    total_turnover: float
    compliance_violations: int
