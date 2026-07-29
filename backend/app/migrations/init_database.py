"""Apply the registered InsightQuant database migrations."""

from sqlalchemy import Integer, inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.database import engine
from app.migrations.registry import MIGRATIONS


def _migration_version_type(connection: Connection) -> object:
    """Return the existing type of the schema-migration version column."""

    return next(
        column["type"]
        for column in inspect(connection).get_columns("schema_migrations")
        if column["name"] == "version"
    )


async def _normalize_legacy_migration_history(connection: AsyncConnection) -> None:
    """Upgrade the initial integer history written by the first Python runner."""

    version_type = await connection.run_sync(_migration_version_type)
    if connection.dialect.name != "postgresql" or not isinstance(version_type, Integer):
        return

    await connection.execute(
        text(
            "ALTER TABLE schema_migrations ALTER COLUMN version TYPE VARCHAR(64) "
            "USING version::VARCHAR"
        ),
    )
    await connection.execute(
        text(
            "UPDATE schema_migrations SET version = :version WHERE version = '1'",
        ),
        {"version": MIGRATIONS[0][0]},
    )


async def migrate_database() -> None:
    """Apply every pending migration in one transaction."""

    async with engine.begin() as connection:
        await connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "version VARCHAR(64) PRIMARY KEY, "
                "applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            ),
        )
        await _normalize_legacy_migration_history(connection)
        applied_versions = set(
            (await connection.scalars(text("SELECT version FROM schema_migrations"))).all(),
        )

        for version, migration in MIGRATIONS:
            if version in applied_versions:
                continue
            await migration(connection)
            await connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": version},
            )
