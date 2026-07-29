"""Create the current InsightQuant schema and upgrade the legacy run table."""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncConnection

BACKTEST_RUN_COLUMN_TYPES = {
    "dataset_id": "VARCHAR(128)",
    "artifacts": "JSON",
    "error_message": "TEXT",
    "error_details": "JSON",
    "config_checksum": "VARCHAR(64)",
    "provenance": "JSON",
}


def _table_column_names(connection: Connection) -> set[str]:
    """Return the existing backtest-run columns through SQLAlchemy inspection."""

    return {
        column["name"]
        for column in inspect(connection).get_columns("backtest_runs")
    }


async def upgrade(connection: AsyncConnection) -> None:
    """Create the schema and add v0.1 backtest-run metadata when needed."""

    await connection.execute(
        text(
            "CREATE TABLE IF NOT EXISTS factors ("
            "id SERIAL PRIMARY KEY, "
            "name VARCHAR(100) NOT NULL UNIQUE, "
            "category VARCHAR(50), "
            "description TEXT, "
            "parameters JSON, "
            "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        ),
    )
    await connection.execute(
        text(
            "CREATE TABLE IF NOT EXISTS strategies ("
            "id SERIAL PRIMARY KEY, "
            "name VARCHAR(100) NOT NULL UNIQUE, "
            "description TEXT, "
            "parameters JSON, "
            "rebalancing_frequency VARCHAR(20), "
            "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        ),
    )
    await connection.execute(
        text(
            "CREATE TABLE IF NOT EXISTS backtest_runs ("
            "id SERIAL PRIMARY KEY, "
            "strategy_id INTEGER REFERENCES strategies(id), "
            "status VARCHAR(20) DEFAULT 'pending', "
            "parameters JSON, "
            "started_at TIMESTAMP, "
            "completed_at TIMESTAMP, "
            "results JSON, "
            "celery_task_id VARCHAR(100), "
            "dataset_id VARCHAR(128), "
            "artifacts JSON, "
            "error_message TEXT, "
            "error_details JSON, "
            "config_checksum VARCHAR(64), "
            "provenance JSON)"
        ),
    )
    existing_columns = await connection.run_sync(_table_column_names)
    for column_name, column_type in BACKTEST_RUN_COLUMN_TYPES.items():
        if column_name not in existing_columns:
            await connection.execute(
                text(f"ALTER TABLE backtest_runs ADD COLUMN {column_name} {column_type}"),
            )

    await connection.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_backtest_runs_dataset_id "
            "ON backtest_runs (dataset_id)",
        ),
    )
    await connection.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_backtest_runs_config_checksum "
            "ON backtest_runs (config_checksum)",
        ),
    )
