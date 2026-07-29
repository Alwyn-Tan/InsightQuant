"""Immutable file-backed storage for large backtest-run artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from data.paths import get_data_root


class RunArtifactStoreError(RuntimeError):
    """Raised when a run artifact cannot be written, read, or verified."""


class RunArtifactStore:
    """Store large run artifacts outside PostgreSQL with immutable references."""

    def __init__(self, data_root: Path | None = None) -> None:
        self.data_root = (data_root or get_data_root()).resolve()
        self.runs_root = self.data_root / "runs"

    def write_artifacts(
        self,
        run_id: int,
        artifacts: dict[str, object],
    ) -> dict[str, dict[str, object]]:
        """Write JSON-safe artifacts once and return metadata stored in PostgreSQL."""

        if run_id <= 0:
            raise RunArtifactStoreError("run_id must be positive")
        run_root = self.runs_root / str(run_id)
        references: dict[str, dict[str, object]] = {}
        for name, artifact in artifacts.items():
            if not _is_valid_artifact_name(name):
                raise RunArtifactStoreError(f"Invalid run artifact name: {name}")
            payload = json.dumps(
                artifact,
                ensure_ascii=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
            path = run_root / f"{name}.json"
            checksum = hashlib.sha256(payload).hexdigest()
            self._write_immutable(path, payload, checksum)
            references[name] = {
                "storage": "file",
                "relative_path": str(path.relative_to(self.data_root)),
                "sha256": checksum,
                "byte_size": len(payload),
                "media_type": "application/json",
                "count": len(artifact) if isinstance(artifact, (list, dict)) else 1,
            }
        return references

    def read_artifact(self, reference: dict[str, object]) -> object:
        """Verify and load a file-backed artifact reference."""

        if reference.get("storage") != "file":
            raise RunArtifactStoreError("Artifact reference does not use file storage")
        relative_path = reference.get("relative_path")
        if not isinstance(relative_path, str):
            raise RunArtifactStoreError("Artifact reference is missing relative_path")
        path = (self.data_root / relative_path).resolve()
        if self.data_root not in path.parents or not path.is_file():
            raise RunArtifactStoreError("Run artifact is missing or escapes the data root")
        payload = path.read_bytes()
        expected_size = reference.get("byte_size")
        expected_checksum = reference.get("sha256")
        if len(payload) != expected_size:
            raise RunArtifactStoreError("Run artifact size does not match its reference")
        if hashlib.sha256(payload).hexdigest() != expected_checksum:
            raise RunArtifactStoreError("Run artifact checksum does not match its reference")
        try:
            return json.loads(payload)
        except json.JSONDecodeError as error:
            raise RunArtifactStoreError("Run artifact contains invalid JSON") from error

    @staticmethod
    def is_file_reference(value: object) -> bool:
        """Return whether a persisted artifact value is a file-backed reference."""

        return isinstance(value, dict) and value.get("storage") == "file"

    def _write_immutable(self, path: Path, payload: bytes, checksum: str) -> None:
        """Create an artifact once; a conflicting rerun cannot overwrite lineage."""

        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            existing = path.read_bytes()
            if hashlib.sha256(existing).hexdigest() != checksum:
                raise RunArtifactStoreError(f"Refusing to overwrite immutable artifact: {path}")
            return
        temporary_path = path.with_suffix(".tmp")
        temporary_path.write_bytes(payload)
        temporary_path.replace(path)


def _is_valid_artifact_name(name: str) -> bool:
    """Allow only simple names used by the backtest artifact contract."""

    return bool(name) and name.replace("_", "").isalnum()
