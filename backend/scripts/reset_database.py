"""Delete all InsightQuant application records and restart their numeric IDs.

This preserves the schema and migration history. Stop API workers before
running it: an in-flight task can otherwise write a run back after the reset.
"""

from __future__ import annotations

import argparse
import asyncio
from typing import TYPE_CHECKING

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

APPLICATION_TABLES = (
    "backtest_runs",
    "factors",
    "strategies",
)
DELETE_ORDER = APPLICATION_TABLES


async def reset_application_data(session: AsyncSession) -> None:
    """Remove application rows while preserving the migrated database schema."""

    connection = await session.connection()
    if connection.dialect.name == "postgresql":
        await session.execute(
            text(f"TRUNCATE TABLE {', '.join(APPLICATION_TABLES)} RESTART IDENTITY")
        )
        return

    for table_name in DELETE_ORDER:
        await session.execute(text(f"DELETE FROM {table_name}"))
    if connection.dialect.name == "sqlite":
        await session.execute(
            text(
                "DELETE FROM sqlite_sequence "
                f"WHERE name IN ({', '.join(repr(table) for table in APPLICATION_TABLES)})"
            )
        )


async def main() -> int:
    """Parse confirmation and reset all application data in one transaction."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm deletion of all application records and ID reset.",
    )
    args = parser.parse_args()
    if not args.yes:
        parser.error("Refusing to delete database records without --yes")

    from app.core.database import async_session_factory, engine

    try:
        async with async_session_factory.begin() as session:
            await reset_application_data(session)
    finally:
        await engine.dispose()

    print("Deleted all InsightQuant application records and reset numeric IDs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
