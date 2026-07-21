"""Compliance API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.services.compliance_service import ComplianceService

router = APIRouter()


@router.get("/compliance/audit-log")
async def get_audit_log(
    event_type: Optional[str] = None,
    strategy_id: Optional[int] = None,
    user_id: Optional[str] = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Query audit trail."""
    logs = await ComplianceService.get_audit_log(
        db=db,
        event_type=event_type,
        strategy_id=strategy_id,
        user_id=user_id,
        limit=limit,
    )
    return {"records": [log.model_dump() for log in logs]}


@router.post("/compliance/audit-log")
async def create_audit_log(
    event_type: str,
    strategy_id: Optional[int] = None,
    details: Optional[dict] = None,
    user_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Log a compliance event."""
    log = await ComplianceService.log_event(
        db=db,
        event_type=event_type,
        strategy_id=strategy_id,
        details=details,
        user_id=user_id or current_user,
    )
    return log


@router.get("/compliance/reports")
async def get_compliance_reports(
    period: str,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Generate compliance reports."""
    report = await ComplianceService.generate_report(db, period)
    return report.model_dump()
