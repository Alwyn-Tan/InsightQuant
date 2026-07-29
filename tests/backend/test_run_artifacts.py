"""Tests for immutable file-backed run artifacts."""

from __future__ import annotations

import pytest
from data.run_artifacts import RunArtifactStore, RunArtifactStoreError


def test_run_artifact_store_writes_verified_references(tmp_path) -> None:
    """Large artifact payloads should not need PostgreSQL JSON storage."""

    store = RunArtifactStore(tmp_path)
    references = store.write_artifacts(
        42,
        {"fills": [{"ticker": "SPY", "fee": 1.25}]},
    )

    reference = references["fills"]
    assert reference["storage"] == "file"
    assert reference["count"] == 1
    assert store.read_artifact(reference) == [{"ticker": "SPY", "fee": 1.25}]


def test_run_artifact_store_rejects_conflicting_overwrite(tmp_path) -> None:
    """A retried task cannot silently replace an artifact for the same run."""

    store = RunArtifactStore(tmp_path)
    store.write_artifacts(42, {"fills": [{"ticker": "SPY"}]})

    with pytest.raises(RunArtifactStoreError, match="overwrite"):
        store.write_artifacts(42, {"fills": [{"ticker": "QQQ"}]})
