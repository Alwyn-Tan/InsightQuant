"""Tests for bounded instrument history used by the dataset detail screen."""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd
import pytest
from app.services.data_service import DataService


class DatasetBackendStub:
    """Minimal immutable-dataset backend used to isolate application formatting."""

    def __init__(self) -> None:
        self.manifest = SimpleNamespace(
            dataset_id="us_etf_daily_0123456789abcdef",
            display_name="US ETF Core 10",
            instruments=["SPY", "QQQ"],
        )
        self.bars = pd.DataFrame(
            {
                "open": [100.0, 101.0, 200.0],
                "high": [101.0, 102.0, 201.0],
                "low": [99.0, 100.0, 199.0],
                "close": [100.5, 101.5, 200.5],
                "volume": [1_000.0, 1_100.0, 2_000.0],
            },
            index=pd.MultiIndex.from_tuples(
                [
                    (pd.Timestamp("2024-01-02"), "SPY"),
                    (pd.Timestamp("2024-01-03"), "SPY"),
                    (pd.Timestamp("2024-01-03"), "QQQ"),
                ],
                names=["date", "ticker"],
            ),
        )

    def load_dataset_manifest(self, _dataset_id: str) -> SimpleNamespace:
        """Return a known manifest."""

        return self.manifest

    def load_dataset(self, _dataset_id: str) -> pd.DataFrame:
        """Return canonical engine-compatible bars."""

        return self.bars


def test_dataset_instrument_bars_return_bounded_serializable_ohlcv() -> None:
    """The UI endpoint receives only the chosen instrument and requested tail."""

    service = DataService()
    service._backend = DatasetBackendStub()

    payload = service.get_dataset_instrument_bars(
        "us_etf_daily_0123456789abcdef", "spy", limit=1
    )

    assert payload["instrument_id"] == "SPY"
    assert payload["dataset_display_name"] == "US ETF Core 10"
    assert payload["bars"] == [
        {
            "session_date": "2024-01-03",
            "open": 101.0,
            "high": 102.0,
            "low": 100.0,
            "close": 101.5,
            "volume": 1_100.0,
        }
    ]


def test_dataset_instrument_bars_reject_unknown_instrument() -> None:
    """The endpoint cannot use a symbol outside the immutable manifest."""

    service = DataService()
    service._backend = DatasetBackendStub()

    with pytest.raises(ValueError, match="not in dataset"):
        service.get_dataset_instrument_bars(
            "us_etf_daily_0123456789abcdef", "TLT", limit=252
        )
