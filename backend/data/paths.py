"""Environment-aware locations for shared research artifacts and configuration."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPOSITORY_ROOT / ".env")


def _path_from_environment(variable_name: str, default_relative_path: str) -> Path:
    """Resolve a configured path relative to the repository when needed."""

    configured_path = Path(os.environ.get(variable_name, default_relative_path)).expanduser()
    if configured_path.is_absolute():
        return configured_path
    return REPOSITORY_ROOT / configured_path


def get_config_root() -> Path:
    """Return the shared configuration root for host or container execution."""

    return _path_from_environment("INSIGHTQUANT_CONFIG_ROOT", "configs")


def get_data_root() -> Path:
    """Return the immutable research-artifact root for host or container execution."""

    return _path_from_environment("INSIGHTQUANT_DATA_ROOT", "data")
