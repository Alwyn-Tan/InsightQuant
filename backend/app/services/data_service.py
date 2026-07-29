"""Data service layer."""

from typing import cast

import pandas as pd

from data.catalog import DatasetCatalogError
from data.service import DataService as DataServiceBackend


class DataService:
    """Service for verified immutable dataset access."""

    def __init__(self):
        self._backend = DataServiceBackend()

    def list_datasets(self) -> list[dict[str, object]]:
        """List the current verified snapshot for each named dataset profile."""

        datasets: list[dict[str, object]] = []
        seen_profiles: set[str] = set()
        for manifest in self._backend.list_datasets():
            try:
                verified = self._backend.load_dataset_manifest(manifest.dataset_id)
            except DatasetCatalogError:
                continue
            if verified.dataset_profile_id in seen_profiles:
                continue
            seen_profiles.add(verified.dataset_profile_id)
            datasets.append(
                {
                    "dataset_id": verified.dataset_id,
                    "dataset_profile_id": verified.dataset_profile_id,
                    "display_name": verified.display_name,
                    "provider": verified.provider,
                    "prepared_at_utc": verified.created_at_utc.isoformat(),
                    "normalized_sha256": verified.normalized_artifact.sha256,
                    "instruments": verified.instruments,
                    "coverage_start": verified.coverage_start.isoformat(),
                    "coverage_end": verified.coverage_end.isoformat(),
                    "frequency": verified.frequency.value,
                    "adjustment_policy": verified.adjustment_policy.value,
                    "row_count": verified.validation_report.row_count,
                    "warnings": [
                        issue.model_dump(mode="json")
                        for issue in verified.validation_report.issues
                        if issue.severity.value == "warning"
                    ],
                }
            )
        return datasets

    def get_dataset_instrument_bars(
        self, dataset_id: str, instrument_id: str, limit: int
    ) -> dict[str, object]:
        """Return a bounded daily OHLCV history from a verified dataset snapshot."""

        manifest = self._backend.load_dataset_manifest(dataset_id)
        normalized_instrument_id = instrument_id.upper()
        if normalized_instrument_id not in manifest.instruments:
            raise ValueError(
                f"Instrument {normalized_instrument_id} is not in dataset {manifest.display_name}"
            )

        bars = self._backend.load_dataset(dataset_id)
        instrument_bars = bars.xs(normalized_instrument_id, level="ticker").tail(limit)
        return {
            "dataset_id": manifest.dataset_id,
            "dataset_display_name": manifest.display_name,
            "instrument_id": normalized_instrument_id,
            "bars": [
                {
                    "session_date": cast(pd.Timestamp, session_date)
                    .date()
                    .isoformat(),
                    "open": float(row.open),
                    "high": float(row.high),
                    "low": float(row.low),
                    "close": float(row.close),
                    "volume": float(row.volume),
                }
                for session_date, row in instrument_bars.iterrows()
            ],
        }
