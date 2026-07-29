"""Tests for immutable dataset preparation helpers."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
from data.contracts import ValidationSeverity
from data.preparation import (
    DatasetPreparer,
    _classify_boundary_issues,
    _raw_frame_with_session_date,
)


def test_raw_frame_preserves_provider_session_dates() -> None:
    """A raw Parquet-ready frame retains dates that would otherwise be its index."""

    provider_frame = pd.DataFrame(
        {"Open": [100.0, 101.0], "Close": [100.5, 101.5]},
        index=pd.DatetimeIndex(["2024-01-02", "2024-01-03"], name="Date"),
    )

    raw_frame = _raw_frame_with_session_date(provider_frame)

    assert raw_frame.columns.tolist() == ["session_date", "Open", "Close"]
    assert raw_frame["session_date"].astype(str).tolist() == [
        "2024-01-02",
        "2024-01-03",
    ]
    assert raw_frame[["Open", "Close"]].equals(
        provider_frame.reset_index()[["Open", "Close"]]
    )


def test_boundary_issues_distinguish_non_trading_and_in_progress_sessions() -> None:
    """Known exchange closures and an unfinished current session remain warnings."""

    issues = _classify_boundary_issues(
        requested_start=date(2007, 1, 1),
        observed_start=date(2007, 1, 3),
        observed_end=date(2026, 7, 24),
        requested_end=date(2026, 7, 27),
        as_of_market_date=date(2026, 7, 27),
    )

    assert [issue.code for issue in issues] == [
        "REQUEST_START_NON_TRADING_SESSION",
        "REQUEST_END_AWAITING_COMPLETED_SESSION",
    ]
    assert all(issue.severity is ValidationSeverity.WARNING for issue in issues)


def test_boundary_issues_reject_missing_historical_sessions() -> None:
    """A completed exchange session missing from the request is a validation error."""

    issues = _classify_boundary_issues(
        requested_start=date(2024, 1, 2),
        observed_start=date(2024, 1, 4),
        observed_end=date(2024, 1, 5),
        requested_end=date(2024, 1, 5),
        as_of_market_date=date(2024, 1, 6),
    )

    assert issues[0].code == "REQUEST_START_MISSING_SESSIONS"
    assert issues[0].severity is ValidationSeverity.ERROR


def test_preparation_reuses_an_identical_immutable_snapshot(tmp_path: Path) -> None:
    """Volatile retrieval timestamps must not create duplicate datasets or raw files."""

    config_path = tmp_path / "universe.yaml"
    config_path.write_text(
        """\
universe_id: us_etf
version: "0.1"
dataset_profile_id: us_etf_core_10_daily
display_name: US ETF Core 10
asset_class: us_listed_etf
currency: USD
frequency: 1d
membership_policy: static
research_start: "2024-01-01"
price_adjustment_policy: provider_adjusted_research_prices
instruments:
  - instrument_id: SPY
    label: US large-cap equity
""",
        encoding="utf-8",
    )
    provider_frame = pd.DataFrame(
        {
            "Open": [100.0, 101.0],
            "High": [101.0, 102.0],
            "Low": [99.0, 100.0],
            "Close": [100.5, 101.5],
            "Adj Close": [100.5, 101.5],
            "Volume": [1_000.0, 1_100.0],
        },
        index=pd.DatetimeIndex(["2024-01-02", "2024-01-03"]),
    )
    preparer = DatasetPreparer(tmp_path / "data", config_path)
    preparer._download_raw = lambda _instrument_id, _start, _end: provider_frame.copy()  # type: ignore[method-assign]

    first = preparer.prepare(date(2024, 1, 2), date(2024, 1, 3))
    second = preparer.prepare(date(2024, 1, 2), date(2024, 1, 3))

    assert second.manifest.dataset_id == first.manifest.dataset_id
    assert second.manifest.created_at_utc == first.manifest.created_at_utc
    assert second.manifest_path == first.manifest_path
    assert len(list((tmp_path / "data" / "raw" / "yfinance").iterdir())) == 1
    assert len(list((tmp_path / "data" / "processed" / "us_etf_daily").iterdir())) == 1
