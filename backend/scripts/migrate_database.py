"""Create or upgrade the InsightQuant database schema."""

from __future__ import annotations

import asyncio

from app.core.database import engine
from app.migrations import migrate_database


async def main() -> int:
    """Apply all additive schema migrations and release the database engine."""

    try:
        await migrate_database()
    finally:
        await engine.dispose()

    print("InsightQuant database schema is current.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
