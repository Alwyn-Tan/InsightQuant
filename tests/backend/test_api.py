"""Tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"


class TestFactorEndpoints:
    """Tests for factor API endpoints."""

    def test_list_factors(self):
        response = client.get("/api/v1/factors")
        assert response.status_code == 200
        data = response.json()
        assert "factors" in data

    def test_list_available_factors(self):
        response = client.get("/api/v1/factors/available")
        assert response.status_code == 200
        data = response.json()
        assert "factors" in data

    def test_compute_factor(self):
        response = client.post("/api/v1/factors/momentum/compute")
        assert response.status_code == 200
        data = response.json()
        assert data["factor"] == "momentum"
        assert data["status"] == "computed"

    def test_compute_factor_invalid(self):
        response = client.post("/api/v1/factors/invalid_factor/compute")
        assert response.status_code == 404


class TestStrategyEndpoints:
    """Tests for strategy API endpoints."""

    def test_list_strategies(self):
        response = client.get("/api/v1/strategies")
        assert response.status_code == 200
        data = response.json()
        assert "strategies" in data

    def test_list_available_strategies(self):
        response = client.get("/api/v1/strategies/available")
        assert response.status_code == 200
        data = response.json()
        assert "strategies" in data

    def test_run_backtest(self):
        response = client.post("/api/v1/strategies/momentum_tilt/backtest")
        assert response.status_code == 200
        data = response.json()
        assert data["strategy"] == "momentum_tilt"
        assert data["status"] == "queued"
        assert "task_id" in data


class TestBacktestEndpoints:
    """Tests for backtest API endpoints."""

    def test_list_backtests(self):
        response = client.get("/api/v1/backtests")
        assert response.status_code == 200
        data = response.json()
        assert "backtests" in data

    def test_get_backtest(self):
        response = client.get("/api/v1/backtests/1")
        assert response.status_code in [200, 404]  # May or may not exist

    def test_get_backtest_metrics(self):
        response = client.get("/api/v1/backtests/1/metrics")
        assert response.status_code in [200, 404]


class TestDataEndpoints:
    """Tests for data API endpoints."""

    def test_get_universe(self):
        response = client.get("/api/v1/data/universe/SPY")
        assert response.status_code == 200
        data = response.json()
        assert data["universe"] == "SPY"
        assert "constituents" in data

    def test_load_data(self):
        response = client.post("/api/v1/data/load", json={
            "tickers": ["AAPL", "MSFT"],
            "start": "2020-01-01",
            "end": "2023-12-31",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "loaded"


class TestComplianceEndpoints:
    """Tests for compliance API endpoints."""

    def test_get_audit_log(self):
        response = client.get("/api/v1/compliance/audit-log")
        assert response.status_code == 200
        data = response.json()
        assert "records" in data

    def test_get_compliance_reports(self):
        response = client.get("/api/v1/compliance/reports?period=2024-01")
        assert response.status_code == 200
        data = response.json()
        assert "period" in data
