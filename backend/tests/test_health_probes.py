"""
Phase 4B.3: Dedicated Liveness & Readiness Probes Tests.

Tests covering:
1. GET /api/health/liveness returns HTTP 200 {"status": "alive"}
2. Liveness probe is independent of DB and Redis failure
3. GET /api/health/readiness returns HTTP 200 when DB and Redis are healthy
4. Readiness returns HTTP 503 on Database failure
5. Readiness returns HTTP 503 on Redis failure
6. Readiness response exposes zero secrets or credentials
7. Readiness response exposes zero stack traces
8. Legacy /api/health endpoint compatibility
"""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ============================================================
# 1. LIVENESS PROBE TESTS
# ============================================================

def test_liveness_returns_200_ok():
    """GET /api/health/liveness returns HTTP 200 with status='alive'."""
    response = client.get("/api/health/liveness")
    assert response.status_code == 200
    data = response.json()
    assert data == {"status": "alive"}


@patch("app.db.session.get_db")
@patch("app.core.redis_client.RedisClient.get_instance")
def test_liveness_independent_of_db_and_redis(mock_redis_inst, mock_get_db):
    """Liveness probe must return 200 OK even if DB and Redis are completely down."""
    mock_get_db.side_effect = RuntimeError("Database crashed")
    
    mock_redis = MagicMock()
    mock_redis.is_alive.return_value = False
    mock_redis_inst.return_value = mock_redis

    response = client.get("/api/health/liveness")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


# ============================================================
# 2. READINESS PROBE TESTS
# ============================================================

@patch("app.core.redis_client.RedisClient.get_instance")
def test_readiness_returns_200_when_healthy(mock_redis_inst):
    """GET /api/health/readiness returns 200 OK when DB and Redis check pass."""
    mock_redis = MagicMock()
    mock_redis.is_alive.return_value = True
    mock_redis.client.ping = AsyncMock(return_value=True)
    mock_redis_inst.return_value = mock_redis

    response = client.get("/api/health/readiness")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["checks"]["database"] == "ok"
    assert data["checks"]["redis"] == "ok"


@patch("sqlalchemy.orm.Session.execute")
@patch("app.core.redis_client.RedisClient.get_instance")
def test_readiness_returns_503_on_db_failure(mock_redis_inst, mock_db_exec):
    """Readiness returns HTTP 503 when Database query fails."""
    mock_db_exec.side_effect = Exception("DB Connection Refused")

    mock_redis = MagicMock()
    mock_redis.is_alive.return_value = True
    mock_redis.client.ping = AsyncMock(return_value=True)
    mock_redis_inst.return_value = mock_redis

    response = client.get("/api/health/readiness")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "not_ready"
    assert data["checks"]["database"] == "unavailable"


@patch("app.core.redis_client.RedisClient.get_instance")
def test_readiness_returns_503_on_redis_failure(mock_redis_inst):
    """Readiness returns HTTP 503 when Redis ping fails."""
    mock_redis = MagicMock()
    mock_redis.is_alive.return_value = True
    mock_redis.client.ping = AsyncMock(side_effect=ConnectionError("Redis connection lost"))
    mock_redis_inst.return_value = mock_redis

    response = client.get("/api/health/readiness")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "not_ready"
    assert data["checks"]["redis"] == "unavailable"


def test_readiness_security_no_credentials_or_stack_traces():
    """Readiness response must contain no credentials or exception tracebacks."""
    response = client.get("/api/health/readiness")
    body_text = response.text.lower()

    assert "traceback" not in body_text
    assert "password" not in body_text
    assert "secret" not in body_text
    assert "postgresql://" not in body_text
    assert "redis://" not in body_text


# ============================================================
# 3. LEGACY ENDPOINT COMPATIBILITY
# ============================================================

def test_legacy_health_check_compatibility():
    """GET /api/health legacy endpoint remains functional for dashboard compatibility."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "redis" in data
    assert "models_loaded" in data


# --- Merged from test_health.py ---
import pytest
from fastapi import status


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/api/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"
