"""SQLAlchemy ORM models."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Universe(Base):
    """Universe model (e.g., SPY, QQQ)."""

    __tablename__ = "universes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    constituents = relationship("UniverseConstituent", back_populates="universe")


class UniverseConstituent(Base):
    """Universe constituent model (time-varying membership)."""

    __tablename__ = "universe_constituents"

    id = Column(Integer, primary_key=True, index=True)
    universe_id = Column(Integer, ForeignKey("universes.id"))
    ticker = Column(String(10), nullable=False, index=True)
    entry_date = Column(DateTime, nullable=False)
    exit_date = Column(DateTime, nullable=True)

    universe = relationship("Universe", back_populates="constituents")


class Factor(Base):
    """Factor model."""

    __tablename__ = "factors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    category = Column(String(50))
    description = Column(Text)
    parameters = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class Strategy(Base):
    """Strategy model."""

    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text)
    parameters = Column(JSON)
    rebalancing_frequency = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)

    backtest_runs = relationship("BacktestRun", back_populates="strategy")


class BacktestRun(Base):
    """Backtest run model."""

    __tablename__ = "backtest_runs"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"))
    status = Column(String(20), default="pending")
    parameters = Column(JSON)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    results = Column(JSON)
    celery_task_id = Column(String(100))

    strategy = relationship("Strategy", back_populates="backtest_runs")


class AuditLog(Base):
    """Audit log model."""

    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    event_type = Column(String(50), nullable=False)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=True)
    details = Column(JSON)
    user_id = Column(String(100))
