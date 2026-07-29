#!/usr/bin/env python3
"""Seed the v0.1 database metadata required by the local workbench."""

from __future__ import annotations

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory, engine
from app.core.models import Factor, Strategy


async def seed_factors(db: AsyncSession) -> None:
    """Create only the two price-derived factors supported in v0.1."""

    factors = [
        Factor(
            name="momentum",
            category="cross_sectional",
            description="12-month minus 1-month return momentum",
            parameters={"lookback_long": 252, "lookback_short": 21},
        ),
        Factor(
            name="trend",
            category="time_series",
            description="Linear regression slope trend factor",
            parameters={"lookback": 63},
        ),
    ]
    existing_names = set((await db.execute(select(Factor.name))).scalars())
    db.add_all([factor for factor in factors if factor.name not in existing_names])


async def seed_strategies(db: AsyncSession) -> None:
    """Create the long-only strategy records exposed by the v0.1 workbench."""

    strategies = [
        Strategy(
            name="equal_weight_baseline",
            description="Long-only monthly equal-weight ETF baseline",
            parameters={},
            rebalancing_frequency="monthly",
        ),
        Strategy(
            name="momentum_rotation",
            description="Long-only monthly 12-month-minus-1-month momentum rotation",
            parameters={"lookback_long": 252, "lookback_short": 21, "num_positions": 5},
            rebalancing_frequency="monthly",
        ),
        Strategy(
            name="trend_filtered_momentum_rotation",
            description="Long-only monthly momentum rotation above a 200-day trend average",
            parameters={
                "lookback_long": 252,
                "lookback_short": 21,
                "trend_lookback": 200,
                "num_positions": 5,
            },
            rebalancing_frequency="monthly",
        ),
    ]
    existing_names = set((await db.execute(select(Strategy.name))).scalars())
    db.add_all([strategy for strategy in strategies if strategy.name not in existing_names])


async def seed_database() -> None:
    """Seed v0.1 metadata in one transaction."""

    try:
        async with async_session_factory.begin() as db:
            await seed_factors(db)
            await seed_strategies(db)
    finally:
        await engine.dispose()

    print("Seeded the fixed v0.1 factor and strategy catalog.")


if __name__ == "__main__":
    asyncio.run(seed_database())
