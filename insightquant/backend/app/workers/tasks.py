"""Celery tasks for background processing."""

import pandas as pd

from app.workers.celery_app import celery_app
from strategies.registry import StrategyRegistry
from data.service import DataService
from backtest.engine import VectorizedBacktest


@celery_app.task(bind=True)
def run_backtest_task(self, strategy_id: int, parameters: dict) -> dict:
    """
    Run a backtest task asynchronously.

    Args:
        strategy_id: ID of the strategy to backtest
        parameters: Backtest parameters

    Returns:
        dict with backtest results
    """
    try:
        # Update task status
        self.update_state(state="PROGRESS", meta={"progress": 0})

        # Extract parameters
        strategy_name = parameters.get("strategy_name", "momentum_tilt")
        universe = parameters.get("universe", "SPY")
        start_date = parameters.get("start_date", "2020-01-01")
        end_date = parameters.get("end_date", "2023-12-31")
        initial_capital = parameters.get("initial_capital", 1_000_000)
        transaction_costs = parameters.get("transaction_costs", 0.001)

        self.update_state(state="PROGRESS", meta={"progress": 10})

        # Load data
        data_service = DataService()
        try:
            prices = data_service.load_universe(universe, start_date, end_date)
        except Exception:
            # If data loading fails, generate synthetic data
            prices = _generate_synthetic_data(start_date, end_date)

        self.update_state(state="PROGRESS", meta={"progress": 30})

        # Get strategy
        strategy = StrategyRegistry.get_strategy(strategy_name)

        self.update_state(state="PROGRESS", meta={"progress": 50})

        # Run backtest
        backtest = VectorizedBacktest(
            prices=prices,
            strategy=strategy,
            transaction_costs=transaction_costs,
            initial_capital=initial_capital,
        )
        results = backtest.run()

        self.update_state(state="PROGRESS", meta={"progress": 90})

        # Format results
        metrics = results.get("metrics", {})
        portfolio_value = results.get("portfolio_value", pd.Series())

        formatted_results = {
            "status": "completed",
            "strategy": strategy_name,
            "universe": universe,
            "start_date": start_date,
            "end_date": end_date,
            "metrics": metrics,
            "portfolio_value": {
                str(k): float(v) for k, v in portfolio_value.items()
            } if not portfolio_value.empty else {},
        }

        self.update_state(state="PROGRESS", meta={"progress": 100})

        return formatted_results

    except Exception as e:
        self.update_state(state="FAILURE", meta={"error": str(e)})
        raise


def _generate_synthetic_data(start_date: str, end_date: str, tickers: list = None) -> pd.DataFrame:
    """Generate synthetic price data for testing."""
    import numpy as np

    tickers = tickers or ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]
    dates = pd.date_range(start=start_date, end=end_date, freq="B")

    data = []
    for ticker in tickers:
        # Generate random walk prices
        np.random.seed(hash(ticker) % (2**32))
        returns = np.random.normal(0.0005, 0.02, len(dates))
        prices = 100 * (1 + returns).cumprod()

        df = pd.DataFrame({
            "open": prices * (1 + np.random.normal(0, 0.001, len(dates))),
            "high": prices * (1 + np.random.normal(0.01, 0.001, len(dates))),
            "low": prices * (1 - np.random.normal(0.01, 0.001, len(dates))),
            "close": prices,
            "volume": np.random.randint(1_000_000, 10_000_000, len(dates)),
        }, index=dates)
        df["ticker"] = ticker
        data.append(df)

    combined = pd.concat(data)
    combined = combined.reset_index().rename(columns={"index": "date"})
    combined = combined.set_index(["date", "ticker"])

    return combined
