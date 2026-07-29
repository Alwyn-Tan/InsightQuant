"""Versioned contracts for daily market-data snapshots.

The contracts in this module describe research data after it has been fetched,
normalised, and validated. They deliberately do not perform provider I/O or
write artifacts; those responsibilities belong to the preparation service.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Sha256 = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
InstrumentId = Annotated[str, Field(pattern=r"^[A-Z0-9.\-]{1,32}$")]
DatasetProfileId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{2,63}$")]


class DataFrequency(StrEnum):
    """Supported market-data frequencies."""

    DAILY = "1d"


class AdjustmentPolicy(StrEnum):
    """How provider prices are transformed for research use."""

    PROVIDER_ADJUSTED_RESEARCH_PRICES = "provider_adjusted_research_prices"


class ValidationSeverity(StrEnum):
    """Severity of an issue found while validating a snapshot."""

    WARNING = "warning"
    ERROR = "error"


class ArtifactReference(BaseModel):
    """Immutable artifact location and content identity.

    Paths are relative to ``INSIGHTQUANT_DATA_ROOT`` so a manifest remains
    portable when the data root is moved or restored from backup.
    """

    relative_path: str = Field(min_length=1)
    sha256: Sha256
    byte_size: int = Field(ge=0)
    media_type: str = Field(min_length=1)


class DailyBar(BaseModel):
    """One normalised US-ETF daily bar.

    Price fields use the manifest's adjustment policy and are therefore not
    interchangeable with raw provider prices. The canonical Parquet dataset is
    a collection of these rows indexed by ``session_date`` and ``instrument_id``.
    """

    session_date: date
    instrument_id: InstrumentId
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(ge=0)
    currency: Literal["USD"] = "USD"

    @model_validator(mode="after")
    def validate_price_range(self) -> DailyBar:
        """Reject bars whose OHLC relationship is impossible."""

        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("low/high must enclose open and close")
        if self.low > self.high:
            raise ValueError("low cannot exceed high")
        return self


class ValidationIssue(BaseModel):
    """A deterministic issue emitted by data-snapshot validation."""

    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{2,63}$")
    severity: ValidationSeverity
    message: str = Field(min_length=1)
    instrument_id: InstrumentId | None = None
    session_date: date | None = None


class ValidationReport(BaseModel):
    """Machine-readable output of canonical dataset validation."""

    contract_version: Literal["1.0"] = "1.0"
    comparison_relative_tolerance: float = Field(default=1e-12, ge=0)
    comparison_absolute_tolerance: float = Field(default=1e-12, ge=0)
    validated_at_utc: datetime
    row_count: int = Field(ge=0)
    instrument_count: int = Field(ge=0)
    issues: list[ValidationIssue] = Field(default_factory=list)

    @field_validator("validated_at_utc")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        """Ensure validation events are comparable across environments."""

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("validated_at_utc must include a timezone")
        return value

    @property
    def has_errors(self) -> bool:
        """Return whether validation found a release-blocking issue."""

        return any(issue.severity is ValidationSeverity.ERROR for issue in self.issues)


class UniverseInstrument(BaseModel):
    """A static research-universe member."""

    instrument_id: InstrumentId
    label: str = Field(min_length=1)


class UniverseDefinition(BaseModel):
    """Versioned static-universe configuration used for snapshot preparation."""

    universe_id: Literal["us_etf"]
    version: Literal["0.1"] = "0.1"
    dataset_profile_id: DatasetProfileId
    display_name: str = Field(min_length=1, max_length=120)
    asset_class: Literal["us_listed_etf"]
    currency: Literal["USD"]
    frequency: DataFrequency = DataFrequency.DAILY
    membership_policy: Literal["static"]
    research_start: date
    price_adjustment_policy: AdjustmentPolicy
    instruments: list[UniverseInstrument] = Field(min_length=1)

    @field_validator("instruments")
    @classmethod
    def require_unique_instruments(
        cls, value: list[UniverseInstrument]
    ) -> list[UniverseInstrument]:
        """Reject a configuration that could produce duplicate bars."""

        identifiers = [instrument.instrument_id for instrument in value]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("instruments must be unique")
        return value


class DatasetManifest(BaseModel):
    """Immutable provenance record for one validated normalized dataset."""

    contract_version: Literal["1.0"] = "1.0"
    dataset_id: str = Field(pattern=r"^us_etf_daily_[a-f0-9]{16,64}$")
    dataset_profile_id: DatasetProfileId
    display_name: str = Field(min_length=1, max_length=120)
    created_at_utc: datetime
    provider: Literal["yfinance"]
    provider_request: dict[str, object]
    frequency: DataFrequency = DataFrequency.DAILY
    timezone: Literal["America/New_York"] = "America/New_York"
    adjustment_policy: AdjustmentPolicy
    instruments: list[InstrumentId] = Field(min_length=1)
    coverage_start: date
    coverage_end: date
    raw_artifacts: list[ArtifactReference] = Field(min_length=1)
    normalized_artifact: ArtifactReference
    validation_artifact: ArtifactReference
    validation_report: ValidationReport
    missing_data_policy: Literal["warn_and_mark_ineligible"]

    @field_validator("created_at_utc")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        """Avoid naive creation timestamps in immutable manifests."""

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at_utc must include a timezone")
        return value

    @field_validator("instruments")
    @classmethod
    def require_unique_instruments(cls, value: list[str]) -> list[str]:
        """Prevent an ambiguous dataset universe."""

        if len(value) != len(set(value)):
            raise ValueError("instruments must be unique")
        return value

    @model_validator(mode="after")
    def validate_coverage_and_report(self) -> DatasetManifest:
        """Ensure one manifest cannot describe an invalid completed dataset."""

        if self.coverage_end < self.coverage_start:
            raise ValueError("coverage_end cannot be before coverage_start")
        if self.validation_report.has_errors:
            raise ValueError("a dataset manifest cannot reference a failed validation report")
        return self
