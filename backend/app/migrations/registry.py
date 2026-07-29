"""Ordered registry of InsightQuant schema migrations."""

from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncConnection

from app.migrations.versions import m0001_initial_schema

Migration = Callable[[AsyncConnection], Awaitable[None]]

MIGRATIONS: tuple[tuple[str, Migration], ...] = (
    ("0001_initial_schema", m0001_initial_schema.upgrade),
)
