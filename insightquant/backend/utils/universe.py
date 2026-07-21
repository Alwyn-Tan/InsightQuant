"""Universe management utilities."""

from typing import List, Dict, Optional
from datetime import datetime

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.models import Universe, UniverseConstituent


class UniverseManager:
    """Manages universe constituents over time."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self._constituents: Dict[str, pd.DataFrame] = {}

    async def load_universe(self, name: str) -> List[str]:
        """Load current constituents for a universe."""
        if self.db:
            result = await self.db.execute(
                select(UniverseConstituent.ticker)
                .join(Universe)
                .where(Universe.name == name)
                .where(UniverseConstituent.exit_date.is_(None))
            )
            tickers = result.scalars().all()
            return list(tickers)

        # Fallback to hardcoded universes
        return self._get_hardcoded_universe(name)

    def _get_hardcoded_universe(self, name: str) -> List[str]:
        """Get hardcoded universe constituents."""
        universes = {
            "SPY": [
                "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "BRK-B",
                "JPM", "JNJ", "V", "PG", "UNH", "HD", "MA", "BAC", "ABBV", "PFE",
                "KO", "PEP", "TMO", "COST", "DIS", "CSCO", "VZ", "ADBE", "CRM",
                "ACN", "WMT", "MRK", "NKE", "ABT", "CMCSA", "XOM", "TXN", "AVGO",
                "QCOM", "NEE", "BMY", "PM", "RTX", "HON", "UNP", "LIN", "AMGN",
                "LOW", "SPGI", "UPS", "MDT", "CVX", "IBM", "GS", "MS", "BLK",
            ],
            "QQQ": [
                "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "PEP",
                "COST", "AVGO", "CSCO", "TMUS", "ADBE", "NFLX", "CMCSA", "AMD",
                "INTC", "QCOM", "TXN", "HON", "AMGN", "SBUX", "INTU", "GILD",
                "MDLZ", "ISRG", "VRTX", "BKNG", "ADP", "FISV", "ATVI", "PYPL",
                "CSX", "MU", "LRCX", "KLAC", "SNPS", "CDNS", "FTNT", "ANSS",
                "DXCM", "ENPH", "PANW", "CRWD", "ZS", "OKTA", "DDOG", "NET",
                "PLTR", "RBLX", "SNOW", "ZM", "DOCU", "UBER", "LYFT", "ABNB",
            ],
            "DIA": [
                "AAPL", "MSFT", "V", "UNH", "JPM", "WMT", "JNJ", "PG", "HD",
                "KO", "DIS", "MRK", "CSCO", "NKE", "TRV", "AXP", "BA", "GS",
                "IBM", "MMM", "INTC", "CVX", "VZ", "CAT", "HON", "AMGN", "MCD",
                "WBA", "CRM", "DOW",
            ],
            "IWM": [
                "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "JPM",
                "JNJ", "V", "PG", "UNH", "HD", "MA", "BAC", "ABBV", "PFE", "KO",
                "PEP", "TMO", "COST", "DIS", "CSCO", "VZ", "ADBE", "CRM", "ACN",
                "WMT", "MRK", "NKE", "ABT", "CMCSA", "XOM", "TXN", "AVGO", "QCOM",
                "NEE", "BMY", "PM", "RTX", "HON", "UNP", "LIN", "AMGN", "LOW",
                "SPGI", "UPS", "MDT", "CVX", "IBM", "GS", "MS", "BLK", "SCHW",
            ],
        }
        return universes.get(name.upper(), [])

    async def get_constituents_on_date(self, name: str, date: datetime) -> List[str]:
        """Get constituents for a universe on a specific date."""
        if self.db:
            result = await self.db.execute(
                select(UniverseConstituent.ticker)
                .join(Universe)
                .where(Universe.name == name)
                .where(UniverseConstituent.entry_date <= date)
                .where(
                    (UniverseConstituent.exit_date.is_(None)) |
                    (UniverseConstituent.exit_date > date)
                )
            )
            tickers = result.scalars().all()
            return list(tickers)

        # Fallback
        return self._get_hardcoded_universe(name)

    async def add_constituent(
        self,
        universe_name: str,
        ticker: str,
        entry_date: datetime,
        exit_date: Optional[datetime] = None,
    ) -> None:
        """Add a constituent to a universe."""
        if not self.db:
            raise RuntimeError("Database session required")

        # Get universe ID
        result = await self.db.execute(
            select(Universe.id).where(Universe.name == universe_name)
        )
        universe_id = result.scalar_one_or_none()

        if not universe_id:
            raise ValueError(f"Universe not found: {universe_name}")

        constituent = UniverseConstituent(
            universe_id=universe_id,
            ticker=ticker,
            entry_date=entry_date,
            exit_date=exit_date,
        )
        self.db.add(constituent)
        await self.db.commit()

    async def remove_constituent(
        self,
        universe_name: str,
        ticker: str,
        exit_date: datetime,
    ) -> None:
        """Mark a constituent as exited from a universe."""
        if not self.db:
            raise RuntimeError("Database session required")

        result = await self.db.execute(
            select(UniverseConstituent)
            .join(Universe)
            .where(Universe.name == universe_name)
            .where(UniverseConstituent.ticker == ticker)
            .where(UniverseConstituent.exit_date.is_(None))
        )
        constituent = result.scalar_one_or_none()

        if constituent:
            constituent.exit_date = exit_date
            await self.db.commit()

    def get_all_universes(self) -> List[str]:
        """Get list of all available universe names."""
        return ["SPY", "QQQ", "DIA", "IWM"]
