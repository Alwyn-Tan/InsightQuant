"""Tests for immutable dataset access through the data service."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from data.service import DataService


def test_load_dataset_adapts_contract_index_for_existing_engine(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The legacy engine receives date/ticker labels without changing bar values."""

    service = DataService(data_root=tmp_path)
    contract_bars = pd.DataFrame(
        {"close": [100.0]},
        index=pd.MultiIndex.from_tuples(
            [(pd.Timestamp("2024-01-02"), "SPY")],
            names=["session_date", "instrument_id"],
        ),
    )
    monkeypatch.setattr(service.dataset_catalog, "load_bars", lambda _: contract_bars)

    engine_bars = service.load_dataset("us_etf_daily_0123456789abcdef")

    assert engine_bars.index.names == ["date", "ticker"]
    assert engine_bars.iloc[0]["close"] == 100.0
