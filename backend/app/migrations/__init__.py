"""Application-managed database migrations."""

from app.migrations.init_database import migrate_database

__all__ = ["migrate_database"]
