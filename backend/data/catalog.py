"""Read and verify immutable normalized market-data datasets."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from data.contracts import ArtifactReference, DatasetManifest


class DatasetCatalogError(RuntimeError):
    """Base error for immutable dataset catalog operations."""


class DatasetNotFoundError(DatasetCatalogError):
    """Raised when the requested completed dataset is absent."""


class DatasetIntegrityError(DatasetCatalogError):
    """Raised when an artifact differs from its recorded manifest identity."""


class DatasetCatalog:
    """Discover, verify, and load completed normalized market-data datasets.

    The catalog is read-only. Dataset creation remains the responsibility of
    ``DatasetPreparer`` so an experiment cannot alter its own input snapshot.
    """

    def __init__(self, data_root: Path) -> None:
        self.data_root = data_root.resolve()
        self.datasets_root = self.data_root / "processed" / "us_etf_daily"

    def list_manifests(self) -> list[DatasetManifest]:
        """Return valid completed manifests ordered by creation time."""

        if not self.datasets_root.exists():
            return []

        manifests: list[DatasetManifest] = []
        for manifest_path in self.datasets_root.glob("*/manifest.json"):
            manifests.append(self._read_manifest(manifest_path))
        return sorted(manifests, key=lambda manifest: manifest.created_at_utc, reverse=True)

    def load_manifest(self, dataset_id: str) -> DatasetManifest:
        """Load the completed immutable manifest identified by ``dataset_id``."""

        manifest_path = self._manifest_path(dataset_id)
        if not manifest_path.is_file():
            raise DatasetNotFoundError(f"Dataset manifest not found: {dataset_id}")
        manifest = self._read_manifest(manifest_path)
        if manifest.dataset_id != dataset_id:
            raise DatasetIntegrityError(
                f"Manifest dataset_id does not match its directory: {manifest.dataset_id}"
            )
        return manifest

    def verify_dataset(self, dataset_id: str) -> DatasetManifest:
        """Verify every artifact referenced by a dataset manifest."""

        manifest = self.load_manifest(dataset_id)
        for artifact in [
            *manifest.raw_artifacts,
            manifest.normalized_artifact,
            manifest.validation_artifact,
        ]:
            self._verify_artifact(artifact)
        return manifest

    def load_bars(self, dataset_id: str) -> pd.DataFrame:
        """Load verified daily bars as the canonical sorted MultiIndex panel."""

        manifest = self.verify_dataset(dataset_id)
        bars_path = self._artifact_path(manifest.normalized_artifact)
        bars = pd.read_parquet(bars_path, engine="pyarrow")
        required_columns = {
            "session_date",
            "instrument_id",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "currency",
        }
        missing_columns = required_columns.difference(bars.columns)
        if missing_columns:
            raise DatasetIntegrityError(
                f"Normalized dataset is missing canonical columns: {sorted(missing_columns)}"
            )
        if len(bars) != manifest.validation_report.row_count:
            raise DatasetIntegrityError(
                "Normalized dataset row count does not match its validation report"
            )

        bars["session_date"] = pd.to_datetime(bars["session_date"])
        return bars.set_index(["session_date", "instrument_id"]).sort_index()

    def _manifest_path(self, dataset_id: str) -> Path:
        if "/" in dataset_id or "\\" in dataset_id or dataset_id in {".", ".."}:
            raise DatasetNotFoundError(f"Invalid dataset identifier: {dataset_id}")
        return self.datasets_root / dataset_id / "manifest.json"

    def _read_manifest(self, manifest_path: Path) -> DatasetManifest:
        try:
            return DatasetManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValidationError) as error:
            raise DatasetIntegrityError(f"Invalid dataset manifest: {manifest_path}") from error

    def _verify_artifact(self, artifact: ArtifactReference) -> None:
        artifact_path = self._artifact_path(artifact)
        if not artifact_path.is_file():
            raise DatasetIntegrityError(f"Dataset artifact is missing: {artifact.relative_path}")
        if artifact_path.stat().st_size != artifact.byte_size:
            raise DatasetIntegrityError(f"Dataset artifact size mismatch: {artifact.relative_path}")
        if _sha256_file(artifact_path) != artifact.sha256:
            raise DatasetIntegrityError(
                f"Dataset artifact checksum mismatch: {artifact.relative_path}"
            )

    def _artifact_path(self, artifact: ArtifactReference) -> Path:
        artifact_path = (self.data_root / artifact.relative_path).resolve()
        if self.data_root not in artifact_path.parents:
            raise DatasetIntegrityError(
                f"Artifact path escapes data root: {artifact.relative_path}"
            )
        return artifact_path


def _sha256_file(path: Path) -> str:
    """Return the content checksum used by immutable artifact references."""

    digest = hashlib.sha256()
    with path.open("rb") as input_file:
        for block in iter(lambda: input_file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
