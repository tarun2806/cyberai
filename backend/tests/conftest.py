"""
Pytest configuration and shared fixtures.
"""
import sys
from unittest.mock import MagicMock

# Stub shap before app import ONLY when the real package cannot be imported
# (e.g. llvmlite unavailable on Python 3.14). When shap is installed, tests
# must exercise the real SHAP engine — a MagicMock would silently fake
# FORENSIC/deep_explain coverage.
try:
    import shap as _real_shap  # noqa: F401
except Exception:
    _shap_stub = MagicMock()
    _shap_stub.TreeExplainer = type("TreeExplainer", (), {})
    _shap_stub.KernelExplainer = MagicMock
    sys.modules["shap"] = _shap_stub

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.db.session import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

TOKEN_USERS = {
    "analyst-token": "analyst@cyberai.io",
    "viewer-token": "viewer@cyberai.io",
    "admin-token": "admin@cyberai.io",
}


class MockRedisManager:
    def is_alive(self):
        return True

    async def connect(self):
        return True

    async def reconnect(self):
        return True

    class _Client:
        async def ping(self):
            return True

        async def script_load(self, script):
            return "mock-script-sha"

        async def evalsha(self, sha, numkeys, *args):
            return [1, "OK", 1]

        async def eval(self, script, numkeys, *args):
            return [1, "OK", 1]

    client = _Client()


class MockModelLoader:
    models = {"network_xgboost_v2": object()}


def _mock_verify_firebase_token(token: str):
    from fastapi import HTTPException

    email = TOKEN_USERS.get(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")
    return {
        "uid": f"uid-{email.split('@')[0]}",
        "email": email,
        "email_verified": True,
        "firebase": {"sign_in_provider": "test"},
    }


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session, monkeypatch):
    """Create a test client with database and infrastructure overrides."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    monkeypatch.setattr(
        "app.core.redis_client.RedisClient.get_instance",
        lambda: MockRedisManager(),
    )
    monkeypatch.setattr("app.api.health.ModelLoader", MockModelLoader)
    monkeypatch.setattr("app.security.firebase_auth.is_firebase_ready", lambda: True)
    monkeypatch.setattr(
        "app.security.firebase_auth.get_firebase_status",
        lambda: {"configured": True, "error": None},
    )
    monkeypatch.setattr(
        "app.security.firebase_auth.verify_firebase_token",
        _mock_verify_firebase_token,
    )

    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers():
    """Return Authorization headers for test users."""

    def _headers(token: str):
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture
def sample_threat_event_data():
    """Sample threat event data for testing."""
    return {
        "threat_score": 85,
        "severity": "HIGH",
        "action": "BLOCK",
        "explanation": "Test threat event",
        "source_ip": "192.168.1.100",
        "destination_ip": "10.0.0.1",
        "threat_type": "malware",
        "confidence": 0.95,
        "temporal_risk": "HIGH",
        "initiated_by_user": "test_user",
        "initiated_by_role": "analyst",
        "explanation_type": "FAST",
        "model_versions_used": {"malware": "current"},
        "endpoint_used": "/api/malware/scan",
        "request_id": "test-request-123",
    }


@pytest.fixture
def sample_user_preferences_data():
    """Sample user preferences data for testing."""
    return {
        "user_id": "test_user_123",
        "display_name": "Test User",
        "phone": "+1234567890",
        "organization": "Test Org",
        "email_alerts": True,
        "push_notifications": False,
        "threat_alerts": True,
        "weekly_report": True,
        "two_factor_enabled": False,
        "session_timeout": 3600,
        "login_alerts": True,
    }


# Build the ASGI middleware stack eagerly while RedisClient.get_instance()
# returns the mock. RateLimitMiddleware binds its Redis manager once, when the
# stack is first built (lazily on the first HTTP request). Several test files
# create their own TestClient(app) without the `client` fixture's monkeypatch;
# if one of them issues the session's first request, the stack would cache the
# real (unavailable) Redis client and every later HTTP test would fail closed
# with HTTP 429. Pre-building the stack here makes the binding deterministic.
from app.core.redis_client import RedisClient as _RedisClient

_prev_redis_instance = _RedisClient._instance
_RedisClient._instance = MockRedisManager()
try:
    app.middleware_stack = app.build_middleware_stack()
finally:
    _RedisClient._instance = _prev_redis_instance
