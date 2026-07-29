"""Immutable US-ETF dataset preparation.

The module fetches explicitly requested daily data, preserves the provider
response, creates provider-adjusted research prices, validates the normalized
panel, and writes a content-addressed dataset manifest. It never falls back to
synthetic data or silently omits an instrument.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import exchange_calendars as xcals
import numpy as np
import pandas as pd
import yaml

from data.catalog import DatasetCatalog, DatasetNotFoundError
from data.contracts import (
    AdjustmentPolicy,
    ArtifactReference,
    DataFrequency,
    DatasetManifest,
    UniverseDefinition,
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)

CONTRACT_VERSION = "1.0"
PARQUET_MEDIA_TYPE = "application/vnd.apache.parquet"
JSON_MEDIA_TYPE = "application/json"
OHLC_COMPARISON_RELATIVE_TOLERANCE = 1e-12
OHLC_COMPARISON_ABSOLUTE_TOLERANCE = 1e-12
NEW_YORK_TIMEZONE = ZoneInfo("America/New_York")
NYSE_CALENDAR = xcals.get_calendar("XNYS")


class DataPreparationError(RuntimeError):
    """Raised when requested data cannot become a valid immutable snapshot."""


@dataclass(frozen=True)
class PreparedDataset:
    """The persisted output of one successful preparation request."""

    manifest: DatasetManifest
    manifest_path: Path


def load_universe_definition(path: Path) -> UniverseDefinition:
    """Load and validate the tracked static-universe configuration."""

    with path.open("r", encoding="utf-8") as config_file:
        payload = yaml.safe_load(config_file)
    if not isinstance(payload, dict):
        raise DataPreparationError(f"Universe configuration is not a mapping: {path}")
    return UniverseDefinition.model_validate(payload)


class ImmutableDataStore:
    """Write-once local storage for raw and normalized research data."""

    def __init__(self, data_root: Path) -> None:
        self.data_root = data_root.resolve()
        self.raw_root = self.data_root / "raw"
        self.processed_root = self.data_root / "processed"

    def write_raw_frame(
        self, request_id: str, instrument_id: str, frame: pd.DataFrame
    ) -> ArtifactReference:
        """Persist one provider response without allowing replacement."""

        destination = self.raw_root / "yfinance" / request_id / f"{instrument_id}.parquet"
        return self._write_frame_once(destination, frame)

    def write_raw_request(self, request_id: str, request: dict[str, object]) -> ArtifactReference:
        """Persist the exact request metadata used for raw data retrieval."""

        destination = self.raw_root / "yfinance" / request_id / "request.json"
        return self._write_json_once(destination, request)

    def write_dataset(
        self,
        dataset_id: str,
        normalized: pd.DataFrame,
        validation_report: ValidationReport,
        manifest_factory: Callable[[ArtifactReference, ArtifactReference], DatasetManifest],
    ) -> tuple[DatasetManifest, Path]:
        """Atomically publish a completed processed dataset exactly once."""

        dataset_root = self.processed_root / "us_etf_daily" / dataset_id
        if dataset_root.exists():
            raise DataPreparationError(f"Dataset already exists and is immutable: {dataset_id}")

        dataset_root.parent.mkdir(parents=True, exist_ok=True)
        staging_root = Path(tempfile.mkdtemp(prefix=f".{dataset_id}-", dir=dataset_root.parent))
        try:
            normalized_artifact = self._write_frame_once(staging_root / "bars.parquet", normalized)
            validation_artifact = self._write_json_once(
                staging_root / "validation.json", validation_report.model_dump(mode="json")
            )
            manifest = manifest_factory(
                self._reference_in_final_dataset(normalized_artifact, dataset_id),
                self._reference_in_final_dataset(validation_artifact, dataset_id),
            )
            self._write_json_once(staging_root / "manifest.json", manifest.model_dump(mode="json"))
            os.replace(staging_root, dataset_root)
        except Exception:
            shutil.rmtree(staging_root, ignore_errors=True)
            raise

        return manifest, dataset_root / "manifest.json"

    def _write_frame_once(self, destination: Path, frame: pd.DataFrame) -> ArtifactReference:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise DataPreparationError(f"Refusing to overwrite immutable artifact: {destination}")
        temporary = destination.with_suffix(f"{destination.suffix}.tmp")
        try:
            frame.to_parquet(temporary, index=False, engine="pyarrow")
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
        return self._artifact_reference(destination, PARQUET_MEDIA_TYPE)

    def _write_json_once(self, destination: Path, payload: object) -> ArtifactReference:
        destination.parent.mkdir(parents=True, exist_ok=True)
        serialized = _canonical_json(payload).encode("utf-8")
        try:
            with destination.open("xb") as output:
                output.write(serialized)
        except FileExistsError as error:
            raise DataPreparationError(
                f"Refusing to overwrite immutable artifact: {destination}"
            ) from error
        return self._artifact_reference(destination, JSON_MEDIA_TYPE)

    def _artifact_reference(self, path: Path, media_type: str) -> ArtifactReference:
        return ArtifactReference(
            relative_path=str(path.relative_to(self.data_root)),
            sha256=_sha256_file(path),
            byte_size=path.stat().st_size,
            media_type=media_type,
        )

    def _reference_in_final_dataset(
        self, staging_reference: ArtifactReference, dataset_id: str
    ) -> ArtifactReference:
        return staging_reference.model_copy(
            update={
                "relative_path": str(
                    Path("processed")
                    / "us_etf_daily"
                    / dataset_id
                    / Path(staging_reference.relative_path).name
                )
            }
        )


class DatasetPreparer:
    """Prepare one immutable provider-adjusted US-ETF daily dataset."""

    def __init__(self, data_root: Path, universe_config: Path) -> None:
        self.store = ImmutableDataStore(data_root)
        self.universe = load_universe_definition(universe_config)

    def prepare(self, start: date, end: date) -> PreparedDataset:
        """Fetch an inclusive date range and publish a validated snapshot."""

        if start > end:
            raise DataPreparationError("start date cannot be after end date")
        if start < self.universe.research_start:
            raise DataPreparationError(
                f"start date cannot precede universe research_start: {self.universe.research_start}"
            )
        if self.universe.price_adjustment_policy != (
            AdjustmentPolicy.PROVIDER_ADJUSTED_RESEARCH_PRICES
        ):
            raise DataPreparationError(
                "Only provider-adjusted research prices are currently supported"
            )

        retrieved_at = datetime.now(UTC)
        raw_frames: list[tuple[str, pd.DataFrame]] = []
        normalized_frames: list[pd.DataFrame] = []
        for instrument in self.universe.instruments:
            raw = self._download_raw(instrument.instrument_id, start, end)
            raw_frames.append((instrument.instrument_id, _raw_frame_with_session_date(raw)))
            normalized_frames.append(self._normalize(instrument.instrument_id, raw))

        normalized = pd.concat(normalized_frames, ignore_index=True)
        normalized = normalized.sort_values(["session_date", "instrument_id"]).reset_index(
            drop=True
        )
        report = self._validate(normalized, start, end)
        if report.has_errors:
            raise DataPreparationError(
                "Data validation failed: "
                + "; ".join(
                    issue.code
                    for issue in report.issues
                    if issue.severity is ValidationSeverity.ERROR
                )
            )

        dataset_id = self._dataset_id(normalized, start, end)
        try:
            existing = DatasetCatalog(self.store.data_root).verify_dataset(dataset_id)
        except DatasetNotFoundError:
            existing = None
        if existing is not None:
            return PreparedDataset(
                manifest=existing,
                manifest_path=(
                    self.store.processed_root / "us_etf_daily" / dataset_id / "manifest.json"
                ),
            )

        request = self._provider_request(start, end, retrieved_at)
        request_id = _sha256_text(_canonical_json(request))[:24]
        raw_artifacts: list[ArtifactReference] = [
            self.store.write_raw_request(request_id, request)
        ]
        for instrument_id, raw_frame in raw_frames:
            raw_artifacts.append(self.store.write_raw_frame(request_id, instrument_id, raw_frame))
        manifest, manifest_path = self.store.write_dataset(
            dataset_id,
            normalized,
            report,
            lambda normalized_artifact, validation_artifact: DatasetManifest(
                dataset_id=dataset_id,
                dataset_profile_id=self.universe.dataset_profile_id,
                display_name=self.universe.display_name,
                created_at_utc=retrieved_at,
                provider="yfinance",
                provider_request=request,
                adjustment_policy=AdjustmentPolicy.PROVIDER_ADJUSTED_RESEARCH_PRICES,
                instruments=[instrument.instrument_id for instrument in self.universe.instruments],
                coverage_start=_frame_boundary_date(
                    normalized, "session_date", use_minimum=True
                ),
                coverage_end=_frame_boundary_date(
                    normalized, "session_date", use_minimum=False
                ),
                raw_artifacts=raw_artifacts,
                normalized_artifact=normalized_artifact,
                validation_artifact=validation_artifact,
                validation_report=report,
                missing_data_policy="warn_and_mark_ineligible",
            ),
        )
        return PreparedDataset(manifest=manifest, manifest_path=manifest_path)

    def _provider_request(
        self, start: date, end: date, retrieved_at: datetime
    ) -> dict[str, object]:
        """Record yfinance's exclusive end parameter alongside user intent."""

        return {
            **self._provider_request_identity(start, end),
            "retrieved_at_utc": retrieved_at.isoformat(),
        }

    def _provider_request_identity(self, start: date, end: date) -> dict[str, object]:
        """Return request semantics that belong in a stable dataset identity."""

        return {
            "provider": "yfinance",
            "instruments": [instrument.instrument_id for instrument in self.universe.instruments],
            "start_inclusive": start.isoformat(),
            "end_inclusive": end.isoformat(),
            "provider_end_exclusive": (end + timedelta(days=1)).isoformat(),
            "interval": DataFrequency.DAILY.value,
            "auto_adjust": False,
            "adjustment_method": "adjust_ohlc_by_adj_close_ratio",
        }

    def _download_raw(self, instrument_id: str, start: date, end: date) -> pd.DataFrame:
        """Download one raw provider response without retries or substitution."""

        try:
            import yfinance as yf
        except ImportError as error:
            raise DataPreparationError("yfinance is required for data preparation") from error

        frame = yf.download(
            instrument_id,
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
        )
        if frame.empty:
            raise DataPreparationError(f"No provider data returned for {instrument_id}")
        return _flatten_yfinance_columns(frame)

    def _normalize(self, instrument_id: str, raw: pd.DataFrame) -> pd.DataFrame:
        """Convert raw yfinance bars to the adjusted canonical schema."""

        expected = {"open", "high", "low", "close", "adj_close", "volume"}
        source = raw.rename(columns=lambda column: str(column).strip().lower().replace(" ", "_"))
        missing = expected.difference(source.columns)
        if missing:
            raise DataPreparationError(
                f"Provider response for {instrument_id} lacks required columns: {sorted(missing)}"
            )

        adjustment_ratio = source["adj_close"] / source["close"]
        normalized = pd.DataFrame(
            {
                "session_date": pd.to_datetime(source.index).date,
                "instrument_id": instrument_id,
                "open": source["open"] * adjustment_ratio,
                "high": source["high"] * adjustment_ratio,
                "low": source["low"] * adjustment_ratio,
                "close": source["adj_close"],
                "volume": source["volume"],
                "currency": "USD",
            }
        )
        return normalized

    def _validate(self, frame: pd.DataFrame, start: date, end: date) -> ValidationReport:
        """Validate canonical data without silently removing invalid observations."""

        issues: list[ValidationIssue] = []
        price_columns = ["open", "high", "low", "close"]
        if frame.duplicated(["session_date", "instrument_id"]).any():
            issues.append(
                ValidationIssue(
                    code="DUPLICATE_DAILY_BAR",
                    severity=ValidationSeverity.ERROR,
                    message="Dataset contains duplicate session_date/instrument_id rows.",
                )
            )
        if frame[price_columns + ["volume"]].isna().any().any():
            issues.append(
                ValidationIssue(
                    code="MISSING_REQUIRED_VALUE",
                    severity=ValidationSeverity.ERROR,
                    message="Dataset contains missing OHLCV values.",
                )
            )
        if (frame[price_columns] <= 0).any().any() or (frame["volume"] < 0).any():
            issues.append(
                ValidationIssue(
                    code="INVALID_OHLCV_VALUE",
                    severity=ValidationSeverity.ERROR,
                    message="Dataset contains non-positive prices or negative volume.",
                )
            )
        lower_bound = frame[["open", "close"]].min(axis=1)
        upper_bound = frame[["open", "close"]].max(axis=1)
        comparison_scale = frame[["open", "high", "low", "close"]].abs().max(axis=1)
        tolerance = np.maximum(
            OHLC_COMPARISON_ABSOLUTE_TOLERANCE,
            OHLC_COMPARISON_RELATIVE_TOLERANCE * comparison_scale,
        )
        invalid_range = (frame["low"] > lower_bound + tolerance) | (
            frame["high"] < upper_bound - tolerance
        )
        if invalid_range.any() or (frame["low"] > frame["high"] + tolerance).any():
            issues.append(
                ValidationIssue(
                    code="INVALID_OHLC_RANGE",
                    severity=ValidationSeverity.ERROR,
                    message=(
                        "Dataset contains OHLC values with an impossible price range after "
                        "the documented floating-point comparison tolerance."
                    ),
                )
            )
        observed = set(frame["instrument_id"])
        expected = {instrument.instrument_id for instrument in self.universe.instruments}
        for instrument_id in sorted(expected.difference(observed)):
            issues.append(
                ValidationIssue(
                    code="MISSING_INSTRUMENT",
                    severity=ValidationSeverity.ERROR,
                    message=f"Dataset contains no rows for {instrument_id}.",
                    instrument_id=instrument_id,
                )
            )
        issues.extend(
            _classify_boundary_issues(
                observed_start=_frame_boundary_date(
                    frame, "session_date", use_minimum=True
                ),
                observed_end=_frame_boundary_date(
                    frame, "session_date", use_minimum=False
                ),
                requested_start=start,
                requested_end=end,
            )
        )

        return ValidationReport(
            comparison_relative_tolerance=OHLC_COMPARISON_RELATIVE_TOLERANCE,
            comparison_absolute_tolerance=OHLC_COMPARISON_ABSOLUTE_TOLERANCE,
            validated_at_utc=datetime.now(UTC),
            row_count=len(frame),
            instrument_count=int(frame["instrument_id"].nunique()),
            issues=issues,
        )

    def _dataset_id(self, normalized: pd.DataFrame, start: date, end: date) -> str:
        """Create a deterministic identity without volatile retrieval metadata."""

        canonical_rows = normalized.to_csv(index=False, lineterminator="\n", float_format="%.12g")
        identity = {
            "contract_version": CONTRACT_VERSION,
            "dataset_profile_id": self.universe.dataset_profile_id,
            "normalized_rows_sha256": _sha256_text(canonical_rows),
            "universe_id": self.universe.universe_id,
            "universe_version": self.universe.version,
            "frequency": self.universe.frequency.value,
            "adjustment_policy": self.universe.price_adjustment_policy.value,
            "provider_request": self._provider_request_identity(start, end),
        }
        return f"us_etf_daily_{_sha256_text(_canonical_json(identity))[:32]}"


def _flatten_yfinance_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Flatten yfinance's single-instrument MultiIndex column variants."""

    result = frame.copy()
    if isinstance(result.columns, pd.MultiIndex):
        result.columns = result.columns.get_level_values(0)
    return result


def _raw_frame_with_session_date(frame: pd.DataFrame) -> pd.DataFrame:
    """Preserve provider bar dates explicitly before writing raw Parquet data.

    Parquet writes with ``index=False`` otherwise discard yfinance's date index,
    making an immutable raw snapshot impossible to normalize or audit later.
    """

    if not isinstance(frame.index, pd.DatetimeIndex):
        raise DataPreparationError("Raw provider frame must have a DatetimeIndex")
    raw_frame = frame.reset_index()
    raw_frame = raw_frame.rename(columns={raw_frame.columns[0]: "session_date"})
    raw_frame["session_date"] = pd.to_datetime(raw_frame["session_date"]).dt.date
    return raw_frame


def _frame_boundary_date(
    frame: pd.DataFrame, column_name: str, *, use_minimum: bool
) -> date:
    """Return a validated Python date from a normalized date column boundary."""

    boundary = frame[column_name].min() if use_minimum else frame[column_name].max()
    if isinstance(boundary, pd.Timestamp):
        return boundary.date()
    if isinstance(boundary, datetime):
        return boundary.date()
    if isinstance(boundary, date):
        return boundary
    raise DataPreparationError(f"{column_name} has no valid date boundary")


def _classify_boundary_issues(
    observed_start: date,
    observed_end: date,
    requested_start: date,
    requested_end: date,
    as_of_market_date: date | None = None,
) -> list[ValidationIssue]:
    """Classify requested-range boundaries with the XNYS session calendar.

    A missing historical exchange session is an error. Non-trading start dates
    and an in-progress current market session are warnings with distinct codes.
    """

    issues: list[ValidationIssue] = []
    session_dates = {
        session.date()
        for session in NYSE_CALENDAR.sessions_in_range(
            pd.Timestamp(requested_start), pd.Timestamp(requested_end)
        )
    }
    market_date = as_of_market_date or datetime.now(NEW_YORK_TIMEZONE).date()

    if requested_start < observed_start:
        missing_start_sessions = sorted(
            session_date
            for session_date in session_dates
            if requested_start <= session_date < observed_start
        )
        if missing_start_sessions:
            issues.append(
                ValidationIssue(
                    code="REQUEST_START_MISSING_SESSIONS",
                    severity=ValidationSeverity.ERROR,
                    message=(
                        f"Requested start {requested_start} is before observed start {observed_start}; "
                        f"missing XNYS sessions begin {missing_start_sessions[0]}."
                    ),
                    session_date=missing_start_sessions[0],
                )
            )
        else:
            issues.append(
                ValidationIssue(
                    code="REQUEST_START_NON_TRADING_SESSION",
                    severity=ValidationSeverity.WARNING,
                    message=(
                        f"Requested start {requested_start} precedes the first XNYS session "
                        f"at {observed_start}."
                    ),
                    session_date=observed_start,
                )
            )

    if requested_end > observed_end:
        missing_end_sessions = sorted(
            session_date
            for session_date in session_dates
            if observed_end < session_date <= requested_end
        )
        if missing_end_sessions and all(
            session_date >= market_date for session_date in missing_end_sessions
        ):
            issues.append(
                ValidationIssue(
                    code="REQUEST_END_AWAITING_COMPLETED_SESSION",
                    severity=ValidationSeverity.WARNING,
                    message=(
                        f"Requested end {requested_end} extends beyond the last completed XNYS "
                        f"session {observed_end}; next requested session is {missing_end_sessions[0]}."
                    ),
                    session_date=missing_end_sessions[0],
                )
            )
        elif missing_end_sessions:
            issues.append(
                ValidationIssue(
                    code="REQUEST_END_MISSING_SESSIONS",
                    severity=ValidationSeverity.ERROR,
                    message=(
                        f"Requested end {requested_end} exceeds observed end {observed_end}; "
                        f"missing XNYS sessions begin {missing_end_sessions[0]}."
                    ),
                    session_date=missing_end_sessions[0],
                )
            )
        else:
            issues.append(
                ValidationIssue(
                    code="REQUEST_END_NON_TRADING_SESSION",
                    severity=ValidationSeverity.WARNING,
                    message=(
                        f"Requested end {requested_end} follows the last observed XNYS session "
                        f"at {observed_end}."
                    ),
                    session_date=observed_end,
                )
            )

    return issues


def _canonical_json(payload: object) -> str:
    """Serialize metadata deterministically for identifiers and immutable files."""

    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str
    )


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as input_file:
        for block in iter(lambda: input_file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
