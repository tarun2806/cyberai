"""
Phase 4A: Production Security & Reliability Hardening Tests.

Tests covering:
- Database configuration (SQLite dev, PostgreSQL production)
- Production configuration validation (secrets, CORS, DB)
- Transaction safety (atomic, rollback, retry)
- Redis reliability (failure, reconnect, degraded behavior)
- ML artifact integrity verification (valid/invalid checksums)
- Global API rate limiting (allowed, exceeded, Redis unavailable)
- RBAC regression
"""

import os
import sys
import json
import hashlib
import tempfile
import time
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import OperationalError, IntegrityError

# ============================================================
# 1. DATABASE CONFIGURATION TESTS
# ============================================================

class TestDatabaseConfiguration:
    """Verify SQLite dev and PostgreSQL production configurations."""

    def test_sqlite_development_configuration(self):
        """SQLite development mode is preserved with check_same_thread=False."""
        from app.config.settings import Settings
        s = Settings(DATABASE_URL="sqlite:///./data/test.db", ENVIRONMENT="development")
        assert s.is_sqlite is True
        assert s.is_production is False

    def test_postgresql_configuration_parsing(self):
        """PostgreSQL connection string is correctly identified."""
        from app.config.settings import Settings
        s = Settings(
            DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/cyberai",
            ENVIRONMENT="development",
        )
        assert s.is_sqlite is False

    def test_pool_configuration_defaults(self):
        """Pool configuration has sensible production defaults."""
        from app.config.settings import Settings
        s = Settings(ENVIRONMENT="development")
        assert s.DB_POOL_SIZE == 20
        assert s.DB_MAX_OVERFLOW == 10
        assert s.DB_POOL_PRE_PING is True
        assert s.DB_POOL_RECYCLE == 1800

    def test_pool_configuration_custom(self):
        """Pool configuration can be overridden via environment."""
        from app.config.settings import Settings
        s = Settings(
            ENVIRONMENT="development",
            DB_POOL_SIZE=50,
            DB_MAX_OVERFLOW=25,
            DB_POOL_RECYCLE=3600,
        )
        assert s.DB_POOL_SIZE == 50
        assert s.DB_MAX_OVERFLOW == 25
        assert s.DB_POOL_RECYCLE == 3600


# ============================================================
# 2. PRODUCTION CONFIGURATION VALIDATION TESTS
# ============================================================

class TestProductionConfigValidation:
    """Verify insecure defaults are rejected in production mode."""

    def test_default_secret_rejected_in_production(self):
        """Production mode must reject the default SECRET_KEY."""
        from app.config.settings import Settings
        with pytest.raises(ValueError, match="SECRET_KEY must be changed"):
            Settings(
                ENVIRONMENT="production",
                DATABASE_URL="postgresql+psycopg2://user:pass@db:5432/cyberai",
                CORS_ORIGINS=["https://soc.example.com"],
                SECRET_KEY="CHANGE-THIS-IN-PRODUCTION-TO-A-SECURE-RANDOM-KEY",
            )

    def test_localhost_cors_rejected_in_production(self):
        """Production mode must reject localhost-only CORS origins."""
        from app.config.settings import Settings
        with pytest.raises(ValueError, match="CORS_ORIGINS contains only localhost"):
            Settings(
                ENVIRONMENT="production",
                DATABASE_URL="postgresql+psycopg2://user:pass@db:5432/cyberai",
                SECRET_KEY="a-secure-random-key-that-is-definitely-not-default-1234",
                CORS_ORIGINS=["http://localhost:3000"],
            )

    def test_sqlite_rejected_in_production(self):
        """Production mode must reject SQLite database."""
        from app.config.settings import Settings
        with pytest.raises(ValueError, match="SQLite is not supported in production"):
            Settings(
                ENVIRONMENT="production",
                DATABASE_URL="sqlite:///./data/cyberai.db",
                SECRET_KEY="a-secure-random-key-that-is-definitely-not-default-1234",
                CORS_ORIGINS=["https://soc.example.com"],
            )

    def test_debug_rejected_in_production(self):
        """Production mode must reject DEBUG=True."""
        from app.config.settings import Settings
        with pytest.raises(ValueError, match="DEBUG mode must be disabled"):
            Settings(
                ENVIRONMENT="production",
                DATABASE_URL="postgresql+psycopg2://user:pass@db:5432/cyberai",
                SECRET_KEY="a-secure-random-key-that-is-definitely-not-default-1234",
                CORS_ORIGINS=["https://soc.example.com"],
                DEBUG=True,
            )

    def test_valid_production_config_accepted(self):
        """Valid production configuration should pass validation."""
        from app.config.settings import Settings
        s = Settings(
            ENVIRONMENT="production",
            DATABASE_URL="postgresql+psycopg2://user:pass@db:5432/cyberai",
            SECRET_KEY="a-secure-random-key-that-is-definitely-not-default-1234",
            CORS_ORIGINS=["https://soc.example.com"],
            DEBUG=False,
        )
        assert s.is_production is True

    def test_development_mode_allows_defaults(self):
        """Development mode allows all default values for convenience."""
        from app.config.settings import Settings
        s = Settings(ENVIRONMENT="development")
        assert s.SECRET_KEY == "CHANGE-THIS-IN-PRODUCTION-TO-A-SECURE-RANDOM-KEY"
        assert s.is_sqlite is True


# ============================================================
# 3. TRANSACTION SAFETY TESTS
# ============================================================

class TestTransactionSafety:
    """Verify atomic transactions and retry behavior."""

    def test_atomic_transaction_commits_on_success(self, db_session):
        """Atomic transaction commits when no error occurs."""
        from app.db.transaction import atomic_transaction
        from app.db.models import UserPreference

        with atomic_transaction(db_session):
            pref = UserPreference(user_id="tx-test-1", display_name="Test")
            db_session.add(pref)

        result = db_session.query(UserPreference).filter_by(user_id="tx-test-1").first()
        assert result is not None
        assert result.display_name == "Test"

    def test_atomic_transaction_rollbacks_on_failure(self, db_session):
        """Atomic transaction rolls back on exception."""
        from app.db.transaction import atomic_transaction
        from app.db.models import UserPreference

        try:
            with atomic_transaction(db_session):
                pref = UserPreference(user_id="tx-test-2", display_name="Rollback Test")
                db_session.add(pref)
                raise ValueError("Simulated failure")
        except ValueError:
            pass

        result = db_session.query(UserPreference).filter_by(user_id="tx-test-2").first()
        assert result is None  # Should not be persisted

    def test_transient_retry_retries_operational_error(self):
        """Transient retry decorator retries on OperationalError."""
        from app.db.transaction import with_transient_retry

        call_count = 0

        @with_transient_retry(max_retries=2, base_backoff_ms=10)
        def flaky_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise OperationalError("database is locked", None, None)
            return "success"

        result = flaky_operation()
        assert result == "success"
        assert call_count == 3  # 2 retries + 1 success

    def test_non_transient_error_not_retried(self):
        """Non-transient errors (IntegrityError) are not retried."""
        from app.db.transaction import with_transient_retry

        call_count = 0

        @with_transient_retry(max_retries=3, base_backoff_ms=10)
        def bad_operation():
            nonlocal call_count
            call_count += 1
            raise IntegrityError("UNIQUE constraint violated", None, None)

        with pytest.raises(IntegrityError):
            bad_operation()
        
        assert call_count == 1  # No retry

    def test_transient_retry_exhaustion(self):
        """Transient retry raises after max retries exhausted."""
        from app.db.transaction import with_transient_retry

        call_count = 0

        @with_transient_retry(max_retries=2, base_backoff_ms=10)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise OperationalError("database is locked", None, None)

        with pytest.raises(OperationalError):
            always_fails()
        
        assert call_count == 3  # initial + 2 retries


# ============================================================
# 4. REDIS RELIABILITY TESTS
# ============================================================

class TestRedisReliability:
    """Verify Redis connection failure and degraded behavior."""

    def test_redis_not_alive_when_client_none(self):
        """RedisClient reports not alive when client is None."""
        from app.core.redis_client import RedisClient
        
        client = RedisClient()
        client.client = None
        assert client.is_alive() is False

    def test_redis_alive_when_client_set(self):
        """RedisClient reports alive when client is set."""
        from app.core.redis_client import RedisClient
        
        client = RedisClient()
        client.client = MagicMock()
        assert client.is_alive() is True

    @pytest.mark.asyncio
    async def test_redis_connect_failure_does_not_crash(self):
        """Redis connection failure degrades gracefully without crashing."""
        from app.core.redis_client import RedisClient
        
        client = RedisClient()
        client.host = "nonexistent-host-that-doesnt-exist"
        client.port = 99999
        client.socket_timeout = 0.1
        client.socket_connect_timeout = 0.1
        
        # Should not raise
        await client.connect()
        assert client.is_alive() is False


# ============================================================
# 5. ML ARTIFACT INTEGRITY TESTS
# ============================================================

class TestArtifactIntegrity:
    """Verify SHA-256 artifact verification."""

    def test_valid_checksum_accepted(self):
        """Artifact with matching SHA-256 is accepted."""
        from app.core.artifact_verifier import verify_artifact

        with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as f:
            f.write(b"test model data for checksum verification")
            f.flush()
            path = f.name

        try:
            expected = hashlib.sha256(b"test model data for checksum verification").hexdigest()
            result = verify_artifact(path, expected)
            assert result.verified is True
            assert result.error is None
        finally:
            os.unlink(path)

    def test_invalid_checksum_rejected(self):
        """Artifact with mismatched SHA-256 is rejected."""
        from app.core.artifact_verifier import verify_artifact

        with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as f:
            f.write(b"original model data")
            f.flush()
            path = f.name

        try:
            wrong_hash = "0000000000000000000000000000000000000000000000000000000000000000"
            result = verify_artifact(path, wrong_hash)
            assert result.verified is False
            assert "mismatch" in result.error.lower()
        finally:
            os.unlink(path)

    def test_missing_artifact_handled(self):
        """Missing artifact file is reported, not crashed."""
        from app.core.artifact_verifier import verify_artifact

        result = verify_artifact("/nonexistent/path/model.pkl", "abc123")
        assert result.verified is False
        assert "not found" in result.error.lower()

    def test_missing_manifest_returns_empty(self):
        """Missing manifest returns empty checksums dict."""
        from app.core.artifact_verifier import get_manifest_checksums

        result = get_manifest_checksums("/nonexistent/manifest.json")
        assert result == {}

    def test_manifest_load_success(self):
        """Valid manifest loads correctly."""
        from app.core.artifact_verifier import load_manifest

        manifest = {
            "version": "1.0.0",
            "artifacts": [
                {"filename": "test.pkl", "subfolder": "models", "sha256": "abc123"}
            ]
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            f.flush()
            path = f.name

        try:
            result = load_manifest(path)
            assert result is not None
            assert len(result["artifacts"]) == 1
        finally:
            os.unlink(path)

    def test_verify_all_artifacts_with_valid_manifest(self):
        """Full verification with valid manifest and matching artifacts."""
        from app.core.artifact_verifier import verify_all_artifacts

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create artifact
            models_dir = os.path.join(tmpdir, "artifacts", "models")
            os.makedirs(models_dir)
            artifact_path = os.path.join(models_dir, "test.pkl")
            with open(artifact_path, "wb") as f:
                f.write(b"trusted model data")

            expected_hash = hashlib.sha256(b"trusted model data").hexdigest()

            # Create manifest
            manifest = {
                "version": "1.0.0",
                "artifacts": [
                    {"filename": "test.pkl", "subfolder": "models", "sha256": expected_hash}
                ]
            }
            manifest_path = os.path.join(tmpdir, "manifest.json")
            with open(manifest_path, "w") as f:
                json.dump(manifest, f)

            report = verify_all_artifacts(manifest_path, os.path.join(tmpdir, "artifacts"))
            assert report.manifest_loaded is True
            assert report.verified_count == 1
            assert report.failed_count == 0
            assert report.all_verified is True


# ============================================================
# 6. RATE LIMITING TESTS
# ============================================================

class TestRateLimiting:
    """Verify tiered rate limiting behavior."""

    def test_request_classification_ingestion(self):
        """POST /api/analyze is classified as ingestion tier."""
        from app.middleware.rate_limit import classify_request
        assert classify_request("POST", "/api/analyze") == "ingestion"

    def test_request_classification_write(self):
        """PATCH to incident endpoints is classified as write tier."""
        from app.middleware.rate_limit import classify_request
        assert classify_request("PATCH", "/api/incidents/INC-123/status") == "write"
        assert classify_request("POST", "/api/incidents/INC-123/notes") == "write"

    def test_request_classification_read(self):
        """GET endpoints are classified as read tier."""
        from app.middleware.rate_limit import classify_request
        assert classify_request("GET", "/api/incidents") == "read"
        assert classify_request("GET", "/api/incidents/INC-123/related") == "read"

    def test_rate_limit_tiers_have_correct_hierarchy(self):
        """Rate limit tiers: ingestion < write < read (from most to least restrictive)."""
        from app.middleware.rate_limit import RATE_TIERS
        ing = RATE_TIERS["ingestion"]
        write = RATE_TIERS["write"]
        read = RATE_TIERS["read"]
        
        # Ingestion is most restrictive
        assert ing[0] < write[0] < read[0]  # per-minute
        assert ing[1] < write[1] < read[1]  # per-hour

    def test_health_endpoint_exempt(self):
        """Health endpoint is exempt from rate limiting."""
        from app.middleware.rate_limit import EXEMPT_PATHS
        assert "/api/health" in EXEMPT_PATHS

    def test_rate_limit_429_response(self, client, auth_headers, monkeypatch):
        """Rate limit exceeded returns HTTP 429."""
        from app.middleware.rate_limit import RateLimitMiddleware

        # Patch the _check_rate_limit method on the class so ALL instances deny
        original_check = RateLimitMiddleware._check_rate_limit

        async def deny_rate_limit(self, ip, tier):
            return False, "Too many requests per minute", 999

        monkeypatch.setattr(RateLimitMiddleware, "_check_rate_limit", deny_rate_limit)

        response = client.get(
            "/api/incidents",
            headers=auth_headers("analyst-token"),
        )
        assert response.status_code == 429
        data = response.json()
        assert data["error"] == "rate_limit_exceeded"


# ============================================================
# 7. RBAC REGRESSION TESTS
# ============================================================

class TestRBACRegression:
    """Verify existing RBAC remains intact after Phase 4A changes."""

    def test_viewer_cannot_modify_incidents(self, client, db_session, auth_headers):
        """Viewer role is blocked from incident write operations."""
        from app.db.models import Incident
        from datetime import datetime

        # Create test incident
        inc = Incident(
            incident_id="INC-RBAC-01",
            status="OPEN",
            severity="HIGH",
            aggregate_score=0.8,
            source_ip="10.0.0.1",
            primary_threat_type="TEST",
            event_count=1,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            first_seen=datetime.utcnow(),
            last_seen=datetime.utcnow(),
        )
        db_session.add(inc)
        db_session.commit()

        # Viewer should be blocked from status change
        response = client.patch(
            "/api/incidents/INC-RBAC-01/status",
            json={"status": "INVESTIGATING"},
            headers=auth_headers("viewer-token"),
        )
        assert response.status_code == 403

    def test_analyst_can_modify_incidents(self, client, db_session, auth_headers):
        """Analyst role can modify incident status."""
        from app.db.models import Incident
        from datetime import datetime

        inc = Incident(
            incident_id="INC-RBAC-02",
            status="OPEN",
            severity="HIGH",
            aggregate_score=0.8,
            source_ip="10.0.0.1",
            primary_threat_type="TEST",
            event_count=1,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            first_seen=datetime.utcnow(),
            last_seen=datetime.utcnow(),
        )
        db_session.add(inc)
        db_session.commit()

        response = client.patch(
            "/api/incidents/INC-RBAC-02/status",
            json={"status": "INVESTIGATING"},
            headers=auth_headers("analyst-token"),
        )
        assert response.status_code == 200

    def test_unauthenticated_blocked(self, client):
        """Unauthenticated requests are blocked."""
        response = client.get("/api/incidents")
        assert response.status_code == 401

    def test_health_endpoint_public(self, client):
        """Health endpoint remains publicly accessible."""
        response = client.get("/api/health")
        assert response.status_code == 200
