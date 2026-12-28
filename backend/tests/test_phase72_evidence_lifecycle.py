"""Phase 7.2 tests: migration 009, EvidenceService lifecycle, tenant isolation, and REST API."""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.canonical_evidence import CanonicalEvidence
from app.core.evidence_service import EvidenceService
from app.db.models import Base, CanonicalEvidenceRecord, Incident, Tenant, UserTenantMembership
from app.db.session import get_db
from app.main import app


def _make_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def _seed_tenants(db):
    now = datetime.utcnow()
    db.add_all([
        Tenant(id="t-a", name="Tenant A", slug="tenant-a", tenant_type="organization", is_active=True, created_at=now),
        Tenant(id="t-b", name="Tenant B", slug="tenant-b", tenant_type="organization", is_active=True, created_at=now),
        UserTenantMembership(user_id="uid-a", tenant_id="t-a", role="analyst", status="active", created_at=now),
        UserTenantMembership(user_id="uid-b", tenant_id="t-b", role="analyst", status="active", created_at=now),
        Incident(
            incident_id="INC-A1", tenant_id="t-a", created_at=now, updated_at=now,
            first_seen=now, last_seen=now, status="OPEN", severity="HIGH",
            aggregate_score=0.8, source_ip="10.0.0.1", primary_threat_type="NETWORK", event_count=1,
        ),
        Incident(
            incident_id="INC-B1", tenant_id="t-b", created_at=now, updated_at=now,
            first_seen=now, last_seen=now, status="OPEN", severity="HIGH",
            aggregate_score=0.8, source_ip="10.0.0.2", primary_threat_type="MALWARE", event_count=1,
        ),
    ])
    db.commit()


def test_migration_009_upgrade_downgrade_reupgrade(tmp_path):
    db_file = tmp_path / "mig009.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_file}"
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=backend_dir, env=env, check=True)
    eng = create_engine(env["DATABASE_URL"])
    assert "canonical_evidence" in inspect(eng).get_table_names()

    subprocess.run([sys.executable, "-m", "alembic", "downgrade", "008_phase43_tenant_fks"], cwd=backend_dir, env=env, check=True)
    eng2 = create_engine(env["DATABASE_URL"])
    assert "canonical_evidence" not in inspect(eng2).get_table_names()

    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=backend_dir, env=env, check=True)
    eng3 = create_engine(env["DATABASE_URL"])
    assert "canonical_evidence" in inspect(eng3).get_table_names()
    eng.dispose()
    eng2.dispose()
    eng3.dispose()


def test_evidence_service_persist_idempotent_and_tenant_isolated():
    eng, db = _make_session()
    try:
        _seed_tenants(db)
        svc = EvidenceService(db)
        ev_id = uuid4()
        ev = CanonicalEvidence(
            evidence_id=ev_id,
            tenant_id="t-a",
            source_module="malware",
            analysis_status="COMPLETE",
            verdict="malicious",
            severity="HIGH",
            confidence=0.82,
            risk_score=0.88,
            model_name="malware_lightgbm_2026_08",
            observed_at=datetime.now(timezone.utc),
            ingested_at=datetime.now(timezone.utc),
        )
        r1 = svc.persist(ev, "t-a", incident_id="INC-A1")
        db.commit()
        r2 = svc.persist(ev, "t-a", incident_id="INC-A1")
        assert r1.id == r2.id == str(ev_id)
        assert svc.get_by_id(str(ev_id), "t-b") is None

        with pytest.raises(PermissionError):
            svc.persist(ev, "t-b")
        with pytest.raises(PermissionError):
            svc.attach_to_incident(str(ev_id), "INC-B1", "t-a")

        summary = svc.summary_for_tenant("t-a")
        assert summary["total"] == 1
        assert summary["by_module"]["malware"] == 1
    finally:
        db.close()
        eng.dispose()


def test_evidence_service_rejects_cross_tenant_incident_link():
    eng, db = _make_session()
    try:
        _seed_tenants(db)
        svc = EvidenceService(db)
        ev = CanonicalEvidence(
            source_module="network",
            analysis_status="INSUFFICIENT_EVIDENCE",
            risk_score=None,
            confidence=None,
        )
        with pytest.raises(PermissionError):
            svc.persist(ev, "t-a", incident_id="INC-B1")
    finally:
        db.close()
        eng.dispose()


def test_evidence_api_tenant_isolation_and_idor():
    eng, db = _make_session()
    _seed_tenants(db)
    svc = EvidenceService(db)
    rec_a = svc.persist(
        CanonicalEvidence(
            source_module="phishing",
            analysis_status="COMPLETE",
            verdict="malicious",
            severity="HIGH",
            risk_score=0.91,
            confidence=0.82,
        ),
        "t-a",
        incident_id="INC-A1",
    )
    svc.persist(
        CanonicalEvidence(
            source_module="malware",
            analysis_status="COMPLETE",
            verdict="malicious",
            severity="CRITICAL",
            risk_score=0.96,
            confidence=0.92,
        ),
        "t-b",
        incident_id="INC-B1",
    )
    db.commit()

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    fake_tokens = {
        "tok-a": {"uid": "uid-a", "email": "a@test.io", "role": "analyst"},
        "tok-b": {"uid": "uid-b", "email": "b@test.io", "role": "analyst"},
    }
    try:
        from unittest.mock import patch, AsyncMock
        with (
            patch("app.security.firebase_auth.is_firebase_ready", return_value=True),
            patch(
                "app.security.firebase_auth.verify_firebase_token",
                side_effect=lambda t: fake_tokens.get(t),
            ),
            patch(
                "app.middleware.rate_limit.RateLimitMiddleware._check_rate_limit",
                new=AsyncMock(return_value=(True, 60, 0)),
            ),
        ):
            r_list_a = client.get("/api/tenants/t-a/evidence", headers={"Authorization": "Bearer tok-a"})
            assert r_list_a.status_code == 200
            assert r_list_a.json()["total"] == 1
            assert r_list_a.json()["evidence"][0]["id"] == rec_a.id

            r_sum_a = client.get("/api/tenants/t-a/evidence/summary", headers={"Authorization": "Bearer tok-a"})
            assert r_sum_a.status_code == 200
            assert r_sum_a.json()["total"] == 1

            r_inc_a = client.get("/api/tenants/t-a/evidence/incident/INC-A1", headers={"Authorization": "Bearer tok-a"})
            assert r_inc_a.status_code == 200
            assert r_inc_a.json()["total"] == 1

            # Cross-tenant access denied
            r_cross = client.get("/api/tenants/t-b/evidence", headers={"Authorization": "Bearer tok-a"})
            assert r_cross.status_code == 403

            # Cross-tenant IDOR on record ID returns 404 in own tenant scope
            r_idor = client.get(f"/api/tenants/t-b/evidence/{rec_a.id}", headers={"Authorization": "Bearer tok-b"})
            assert r_idor.status_code == 404
    finally:
        app.dependency_overrides.clear()
        db.close()
        eng.dispose()
