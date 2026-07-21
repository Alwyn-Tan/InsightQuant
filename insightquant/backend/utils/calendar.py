"""Trading calendar utilities."""

from datetime import datetime, timedelta
from typing import List

import pandas as pd


class TradingCalendar:
    """NYSE trading calendar with holidays and early closes."""

    # Common US market holidays (simplified - in production use exchange-calendars)
    COMMON_HOLIDAYS = {
        "New Year's Day": (1, 1),
        "Martin Luther King Jr. Day": "third_monday_jan",
        "Presidents' Day": "third_monday_feb",
        "Good Friday": "easter_friday",
        "Memorial Day": "last_monday_may",
        "Juneteenth": (6, 19),
        "Independence Day": (7, 4),
        "Labor Day": "first_monday_sep",
        "Thanksgiving": "fourth_thursday_nov",
        "Christmas Day": (12, 25),
    }

    def __init__(self):
        self.holidays = self._generate_holidays()

    def _generate_holidays(self, years: range = None) -> set:
        """Generate trading holidays for given years."""
        if years is None:
            years = range(2000, 2030)

        holidays = set()

        for year in years:
            # Fixed holidays
            holidays.add(datetime(year, 1, 1).date())   # New Year's
            holidays.add(datetime(year, 6, 19).date())   # Juneteenth
            holidays.add(datetime(year, 7, 4).date())    # Independence Day
            holidays.add(datetime(year, 12, 25).date())  # Christmas

            # MLK Day (third Monday in January)
            jan = pd.date_range(start=datetime(year, 1, 1), end=datetime(year, 1, 31), freq="W-MON")
            if len(jan) >= 3:
                holidays.add(jan[2].date())

            # Presidents' Day (third Monday in February)
            feb = pd.date_range(start=datetime(year, 2, 1), end=datetime(year, 2, 28), freq="W-MON")
            if len(feb) >= 3:
                holidays.add(feb[2].date())

            # Memorial Day (last Monday in May)
            may = pd.date_range(start=datetime(year, 5, 1), end=datetime(year, 5, 31), freq="W-MON")
            if len(may) > 0:
                holidays.add(may[-1].date())

            # Labor Day (first Monday in September)
            sep = pd.date_range(start=datetime(year, 9, 1), end=datetime(year, 9, 30), freq="W-MON")
            if len(sep) > 0:
                holidays.add(sep[0].date())

            # Thanksgiving (fourth Thursday in November)
            nov = pd.date_range(start=datetime(year, 11, 1), end=datetime(year, 11, 30), freq="W-THU")
            if len(nov) >= 4:
                holidays.add(nov[3].date())

            # Good Friday (approximate - Friday before Easter Sunday)
            # Using a simplified calculation
            easter = self._calculate_easter(year)
            good_friday = easter - timedelta(days=2)
            holidays.add(good_friday.date())

        return holidays

    @staticmethod
    def _calculate_easter(year: int) -> datetime:
        """Calculate Easter Sunday for a given year."""
        a = year % 19
        b = year // 100
        c = year % 100
        d = b // 4
        e = b % 4
        f = (b + 8) // 25
        g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30
        i = c // 4
        k = c % 4
        l = (32 + 2 * e + 2 * i - h - k) % 7
        m = (a + 11 * h + 22 * l) // 451
        month = (h + l - 7 * m + 114) // 31
        day = ((h + l - 7 * m + 114) % 31) + 1
        return datetime(year, month, day)

    def is_trading_day(self, date: datetime) -> bool:
        """Check if a date is a trading day."""
        date = date.date() if hasattr(date, 'date') else date
        if date.weekday() >= 5:  # Weekend
            return False
        if date in self.holidays:
            return False
        return True

    def get_next_trading_day(self, date: datetime) -> datetime:
        """Get the next trading day."""
        next_day = date + timedelta(days=1)
        while not self.is_trading_day(next_day):
            next_day += timedelta(days=1)
        return next_day

    def get_previous_trading_day(self, date: datetime) -> datetime:
        """Get the previous trading day."""
        prev_day = date - timedelta(days=1)
        while not self.is_trading_day(prev_day):
            prev_day -= timedelta(days=1)
        return prev_day

    def get_trading_days(self, start: str, end: str) -> pd.DatetimeIndex:
        """Get all trading days in a date range."""
        start_dt = pd.to_datetime(start)
        end_dt = pd.to_datetime(end)
        all_days = pd.date_range(start=start_dt, end=end_dt, freq="D")
        trading_days = [d for d in all_days if self.is_trading_day(d)]
        return pd.DatetimeIndex(trading_days)

    def get_rebalancing_dates(
        self, frequency: str, start: str, end: str
    ) -> List[pd.Timestamp]:
        """
        Get rebalancing dates for a given frequency.

        Parameters
        ----------
        frequency : str
            "daily", "weekly", "monthly", "quarterly"
        start : str
            Start date (YYYY-MM-DD).
        end : str
            End date (YYYY-MM-DD).

        Returns
        -------
        list[pd.Timestamp]
            List of rebalancing dates.
        """
        start_dt = pd.to_datetime(start)
        end_dt = pd.to_datetime(end)

        if frequency == "daily":
            dates = pd.date_range(start=start_dt, end=end_dt, freq="B")
        elif frequency == "weekly":
            # Weekly on Fridays (or last trading day of week)
            dates = pd.date_range(start=start_dt, end=end_dt, freq="W-FRI")
        elif frequency == "monthly":
            # Monthly on last trading day of month
            dates = pd.date_range(start=start_dt, end=end_dt, freq="BM")
        elif frequency == "quarterly":
            # Quarterly on last trading day of quarter
            dates = pd.date_range(start=start_dt, end=end_dt, freq="BQ")
        else:
            raise ValueError(f"Unknown frequency: {frequency}")

        # Filter to trading days only
        trading_dates = [d for d in dates if self.is_trading_day(d)]
        return trading_dates
