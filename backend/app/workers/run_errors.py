"""Structured failure payloads for durable research runs."""

from __future__ import annotations

from datetime import UTC, datetime


def backtest_failure_details(error: Exception, *, stage: str) -> dict[str, str | None]:
    """Serialize an execution failure without losing its pipeline context."""

    codes = {
        "configuration_load": "RUN_CONFIGURATION_INVALID",
        "dataset_load": "DATASET_LOAD_FAILED",
        "strategy_load": "STRATEGY_LOAD_FAILED",
        "simulation": "BACKTEST_EXECUTION_FAILED",
        "artifact_serialization": "ARTIFACT_SERIALIZATION_FAILED",
    }
    cause = error.__cause__
    return {
        "code": codes.get(stage, "BACKTEST_TASK_FAILED"),
        "message": str(error),
        "stage": stage,
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "cause_type": type(cause).__name__ if cause else None,
        "cause_message": str(cause) if cause else None,
    }
