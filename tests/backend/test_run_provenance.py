"""Tests for deterministic configuration provenance."""

from __future__ import annotations

from app.core.provenance import canonical_checksum
from app.workers.run_errors import backtest_failure_details


def test_canonical_checksum_is_key_order_independent() -> None:
    """Equivalent JSON configurations must identify the same experiment."""

    first = {
        "execution": {"cost": 0.001, "capital": 1_000_000},
        "dataset_id": "dataset",
    }
    second = {
        "dataset_id": "dataset",
        "execution": {"capital": 1_000_000, "cost": 0.001},
    }

    assert canonical_checksum(first) == canonical_checksum(second)


def test_failure_details_include_stage_and_cause() -> None:
    """Worker failures retain a stable machine-readable classification."""

    try:
        try:
            raise ValueError("original failure")
        except ValueError as cause:
            raise RuntimeError("dataset unavailable") from cause
    except RuntimeError as error:
        details = backtest_failure_details(error, stage="dataset_load")

    assert details["code"] == "DATASET_LOAD_FAILED"
    assert details["stage"] == "dataset_load"
    assert details["cause_type"] == "ValueError"
    assert details["cause_message"] == "original failure"
