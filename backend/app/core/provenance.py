"""Helpers for deterministic run configuration and runtime provenance."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

_TRACKED_PACKAGES = ("pandas", "numpy", "SQLAlchemy", "celery", "pydantic")


def canonical_checksum(value: dict[str, Any]) -> str:
    """Return a stable SHA-256 checksum for a JSON-compatible run configuration."""

    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")
    return sha256(encoded).hexdigest()


def runtime_provenance() -> dict[str, object]:
    """Capture concise, portable information about the executing application."""

    return {
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "git_revision": _git_revision(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {
            package: _package_version(package)
            for package in _TRACKED_PACKAGES
        },
    }


def _package_version(package: str) -> str:
    """Return an installed package version without making provenance collection fail."""

    try:
        return version(package)
    except PackageNotFoundError:
        return "unavailable"


def _git_revision() -> str:
    """Return the checked-out revision, including when no Git metadata is mounted."""

    repository_root = Path(__file__).resolve().parents[3]
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repository_root,
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return "unavailable"
    return completed.stdout.strip() or "unavailable"
