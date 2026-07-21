"""Tests for utility modules."""

import pytest
from datetime import datetime

from utils.calendar import TradingCalendar
from utils.universe import UniverseManager


class TestTradingCalendar:
    """Tests for TradingCalendar."""

    def test_init(self):
        calendar = TradingCalendar()
        assert len(calendar.holidays) > 0

    def test_is_trading_day_weekday(self):
        calendar = TradingCalendar()
        # Monday should be a trading day
        monday = datetime(2024, 1, 8)  # Monday
        assert calendar.is_trading_day(monday)

    def test_is_trading_day_weekend(self):
        calendar = TradingCalendar()
        # Saturday should not be a trading day
        saturday = datetime(2024, 1, 6)
        assert not calendar.is_trading_day(saturday)

    def test_is_trading_day_holiday(self):
        calendar = TradingCalendar()
        # New Year's Day 2024
        new_year = datetime(2024, 1, 1)
        assert not calendar.is_trading_day(new_year)

    def test_get_next_trading_day(self):
        calendar = TradingCalendar()
        # Friday
        friday = datetime(2024, 1, 5)
        next_day = calendar.get_next_trading_day(friday)
        # Should be Monday
        assert next_day.weekday() == 0

    def test_get_trading_days(self):
        calendar = TradingCalendar()
        trading_days = calendar.get_trading_days("2024-01-01", "2024-01-31")
        assert len(trading_days) > 0
        # Should exclude weekends and holidays
        assert all(d.weekday() < 5 for d in trading_days)

    def test_get_rebalancing_dates_monthly(self):
        calendar = TradingCalendar()
        dates = calendar.get_rebalancing_dates("monthly", "2024-01-01", "2024-12-31")
        assert len(dates) > 0

    def test_get_rebalancing_dates_weekly(self):
        calendar = TradingCalendar()
        dates = calendar.get_rebalancing_dates("weekly", "2024-01-01", "2024-12-31")
        assert len(dates) > 0

    def test_get_rebalancing_dates_daily(self):
        calendar = TradingCalendar()
        dates = calendar.get_rebalancing_dates("daily", "2024-01-01", "2024-01-31")
        assert len(dates) > 0

    def test_get_rebalancing_dates_quarterly(self):
        calendar = TradingCalendar()
        dates = calendar.get_rebalancing_dates("quarterly", "2024-01-01", "2024-12-31")
        assert len(dates) > 0


class TestUniverseManager:
    """Tests for UniverseManager."""

    def test_init(self):
        manager = UniverseManager()
        assert manager.db is None

    def test_get_hardcoded_universe_spy(self):
        manager = UniverseManager()
        tickers = manager._get_hardcoded_universe("SPY")
        assert len(tickers) > 0
        assert "AAPL" in tickers
        assert "MSFT" in tickers

    def test_get_hardcoded_universe_qqq(self):
        manager = UniverseManager()
        tickers = manager._get_hardcoded_universe("QQQ")
        assert len(tickers) > 0

    def test_get_hardcoded_universe_unknown(self):
        manager = UniverseManager()
        tickers = manager._get_hardcoded_universe("UNKNOWN")
        assert tickers == []

    def test_get_all_universes(self):
        manager = UniverseManager()
        universes = manager.get_all_universes()
        assert "SPY" in universes
        assert "QQQ" in universes
        assert "DIA" in universes
        assert "IWM" in universes
