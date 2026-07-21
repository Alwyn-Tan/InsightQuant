#!/usr/bin/env python3
"""Seed database with initial data."""

import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, engine
from app.core.models import Universe, UniverseConstituent, Factor, Strategy


async def seed_universes(db: AsyncSession) -> None:
    """Seed universes."""
    universes = [
        Universe(name="SPY", description="S&P 500 Index"),
        Universe(name="QQQ", description="Nasdaq-100 Index"),
        Universe(name="DIA", description="Dow Jones Industrial Average"),
        Universe(name="IWM", description="Russell 2000 Index"),
    ]

    for universe in universes:
        db.add(universe)

    await db.commit()

    # Seed constituents for SPY
    spy = await db.execute(
        Universe.__table__.select().where(Universe.name == "SPY")
    )
    spy_id = spy.scalar_one_or_none()

    if spy_id:
        constituents = [
            "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "BRK-B",
            "JPM", "JNJ", "V", "PG", "UNH", "HD", "MA", "BAC", "ABBV", "PFE",
        ]
        for ticker in constituents:
            db.add(UniverseConstituent(
                universe_id=spy_id,
                ticker=ticker,
                entry_date="2020-01-01",
            ))

    await db.commit()


async def seed_factors(db: AsyncSession) -> None:
    """Seed factors."""
    factors = [
        Factor(
            name="momentum",
            category="cross_sectional",
            description="12-month minus 1-month return momentum",
            parameters={"lookback_long": 252, "lookback_short": 21},
        ),
        Factor(
            name="value",
            category="cross_sectional",
            description="Composite value factor (P/E, P/B, dividend yield)",
            parameters={},
        ),
        Factor(
            name="quality",
            category="cross_sectional",
            description="ROE, earnings stability, leverage",
            parameters={},
        ),
        Factor(
            name="trend",
            category="time_series",
            description="Linear regression slope trend factor",
            parameters={"lookback": 63},
        ),
        Factor(
            name="mean_reversion",
            category="time_series",
            description="Short-term mean reversion factor",
            parameters={"lookback": 5},
        ),
    ]

    for factor in factors:
        db.add(factor)

    await db.commit()


async def seed_strategies(db: AsyncSession) -> None:
    """Seed strategies."""
    strategies = [
        Strategy(
            name="momentum_tilt",
            description="Long-only momentum tilt strategy",
            parameters={"lookback_long": 252, "lookback_short": 21, "num_positions": 50},
            rebalancing_frequency="monthly",
        ),
        Strategy(
            name="value_tilt",
            description="Long-only value tilt strategy",
            parameters={"num_positions": 50},
            rebalancing_frequency="monthly",
        ),
        Strategy(
            name="equal_weight",
            description="Equal weight multi-factor strategy",
            parameters={"factor_names": ["momentum", "value", "quality"], "num_positions": 50},
            rebalancing_frequency="monthly",
        ),
        Strategy(
            name="risk_parity",
            description="Risk parity multi-factor strategy",
            parameters={"factor_names": ["momentum", "value", "quality"], "lookback": 63},
            rebalancing_frequency="monthly",
        ),
        Strategy(
            name="defensive_rotation",
            description="Defensive rotation tactical strategy",
            parameters={"vol_threshold": 0.20, "lookback": 63},
            rebalancing_frequency="weekly",
        ),
    ]

    for strategy in strategies:
        db.add(strategy)

    await db.commit()


async def seed_database() -> None:
    """Seed the database with initial data."""
    async with AsyncSessionLocal() as db:
        try:
            print("Seeding universes...")
            await seed_universes(db)

            print("Seeding factors...")
            await seed_factors(db)

            print("Seeding strategies...")
            await seed_strategies(db)

            print("Database seeded successfully!")
        except Exception as e:
            print(f"Error seeding database: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(seed_database())
