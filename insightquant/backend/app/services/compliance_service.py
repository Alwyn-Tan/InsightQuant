"""Compliance service layer."""

from typing import List, Optional
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.schemas import AuditRecord, ComplianceReport
from app.core.models import AuditLog


class ComplianceService:
    """Service for compliance monitoring and audit logging."""

    @staticmethod
    async def log_event(
        db: AsyncSession,
        event_type: str,
        strategy_id: Optional[int] = None,
        details: Optional[dict] = None,
        user_id: Optional[str] = None,
    ) -> AuditRecord:
        """Log a compliance event to the database."""
        audit_log = AuditLog(
            event_type=event_type,
            strategy_id=strategy_id,
            details=details or {},
            user_id=user_id,
        )
        db.add(audit_log)
        await db.commit()
        await db.refresh(audit_log)
        return AuditRecord.model_validate(audit_log)

    @staticmethod
    async def get_audit_log(
        db: AsyncSession,
        event_type: Optional[str] = None,
        strategy_id: Optional[int] = None,
        user_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditRecord]:
        """Get audit log entries with optional filtering."""
        query = select(AuditLog)

        if event_type:
            query = query.where(AuditLog.event_type == event_type)
        if strategy_id:
            query = query.where(AuditLog.strategy_id == strategy_id)
        if user_id:
            query = query.where(AuditLog.user_id == user_id)

        query = query.order_by(AuditLog.timestamp.desc()).limit(limit)
        result = await db.execute(query)
        logs = result.scalars().all()
        return [AuditRecord.model_validate(log) for log in logs]

    @staticmethod
    async def generate_report(db: AsyncSession, period: str) -> ComplianceReport:
        """Generate a compliance report for a given period."""
        # Count total events
        total_result = await db.execute(select(func.count(AuditLog.id)))
        total_events = total_result.scalar()

        # Count violations (events with 'violation' in type)
        violations_result = await db.execute(
            select(func.count(AuditLog.id)).where(AuditLog.event_type.contains("violation"))
        )
        violations = violations_result.scalar()

        # Calculate total turnover from audit details
        turnover_result = await db.execute(
            select(AuditLog).where(AuditLog.event_type == "trade_executed")
        )
        trades = turnover_result.scalars().all()
        total_turnover = sum(
            (trade.details or {}).get("notional", 0.0)
            for trade in trades
        )

        return ComplianceReport(
            period=period,
            total_trades=total_events or 0,
            total_turnover=total_turnover,
            compliance_violations=violations or 0,
        )
