"""Tests for immutable dataset catalog behavior."""

from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import pytest
from data.catalog import DatasetCatalog, DatasetIntegrityError, DatasetNotFoundError
from data.contracts import (
    AdjustmentPolicy,
    ArtifactReference,
    DatasetManifest,
    ValidationReport,
)

DATASET_ID = "us_etf_daily_0123456789abcdef"


def _artifact_reference(
    data_root: Path, path: Path, media_type: str
) -> ArtifactReference:
    return ArtifactReference(
        relative_path=str(path.relative_to(data_root)),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        byte_size=path.stat().st_size,
        media_type=media_type,
    )


def _write_dataset(data_root: Path) -> DatasetManifest:
    dataset_root = data_root / "processed" / "us_etf_daily" / DATASET_ID
    dataset_root.mkdir(parents=True)
    raw_root = data_root / "raw" / "yfinance" / "request"
    raw_root.mkdir(parents=True)
    raw_path = raw_root / "request.json"
    raw_path.write_text('{"provider":"yfinance"}', encoding="utf-8")

    bars_path = dataset_root / "bars.parquet"
    pd.DataFrame(
        {
            "session_date": [date(2024, 1, 2), date(2024, 1, 2)],
            "instrument_id": ["SPY", "QQQ"],
            "open": [100.0, 200.0],
            "high": [101.0, 201.0],
            "low": [99.0, 199.0],
            "close": [100.5, 200.5],
            "volume": [1_000.0, 2_000.0],
            "currency": ["USD", "USD"],
        }
    ).to_parquet(bars_path, index=False, engine="pyarrow")

    report = ValidationReport(
        validated_at_utc=datetime.now(UTC),
        row_count=2,
        instrument_count=2,
    )
    validation_path = dataset_root / "validation.json"
    validation_path.write_text(report.model_dump_json(), encoding="utf-8")
    manifest = DatasetManifest(
        dataset_id=DATASET_ID,
        dataset_profile_id="us_etf_core_10_daily",
        display_name="US ETF Core 10",
        created_at_utc=datetime.now(UTC),
        provider="yfinance",
        provider_request={"interval": "1d"},
        adjustment_policy=AdjustmentPolicy.PROVIDER_ADJUSTED_RESEARCH_PRICES,
        instruments=["SPY", "QQQ"],
        coverage_start=date(2024, 1, 2),
        coverage_end=date(2024, 1, 2),
        raw_artifacts=[_artifact_reference(data_root, raw_path, "application/json")],
        normalized_artifact=_artifact_reference(
            data_root, bars_path, "application/vnd.apache.parquet"
        ),
        validation_artifact=_artifact_reference(
            data_root, validation_path, "application/json"
        ),
        validation_report=report,
        missing_data_policy="warn_and_mark_ineligible",
    )
    (dataset_root / "manifest.json").write_text(
        manifest.model_dump_json(), encoding="utf-8"
    )
    return manifest


def test_load_bars_verifies_and_returns_canonical_panel(tmp_path: Path) -> None:
    """A completed dataset is loaded as the expected sorted MultiIndex frame."""

    manifest = _write_dataset(tmp_path)

    catalog = DatasetCatalog(tmp_path)

    assert catalog.verify_dataset(manifest.dataset_id) == manifest
    bars = catalog.load_bars(manifest.dataset_id)
    assert bars.index.names == ["session_date", "instrument_id"]
    assert list(bars.index.get_level_values("instrument_id")) == ["QQQ", "SPY"]


def test_load_bars_rejects_tampered_artifact(tmp_path: Path) -> None:
    """A modified normalized artifact cannot be used as research input."""

    _write_dataset(tmp_path)
    bars_path = tmp_path / "processed" / "us_etf_daily" / DATASET_ID / "bars.parquet"
    bars_path.write_bytes(b"tampered")

    with pytest.raises(DatasetIntegrityError, match="size mismatch|checksum mismatch"):
        DatasetCatalog(tmp_path).load_bars(DATASET_ID)


def test_load_manifest_rejects_unknown_dataset(tmp_path: Path) -> None:
    """Catalog lookup must not resolve paths outside a completed dataset."""

    with pytest.raises(DatasetNotFoundError):
        DatasetCatalog(tmp_path).load_manifest("missing_dataset")
