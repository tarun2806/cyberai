"""Regression tests for _enforce_incident_tenant() on legacy /api/incidents/{id} routes."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, Incident, Tenant, ThreatEvent, UserTenantMembership
from app.db.session import get_db
from app.main import app


def _setup():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add_all([
        Tenant(id="t-a", name="Tenant A", slug="tenant-a", tenant_type="organization", is_active=True, created_at=now),
        Tenant(id="t-b", name="Tenant B", slug="tenant-b", tenant_type="organization", is_active=True, created_at=now),
        UserTenantMembership(user_id="uid-a", tenant_id="t-a", role="analyst", status="active", created_at=now),
        UserTenantMembership(user_id="uid-b", tenant_id="t-b", role="analyst", status="active", created_at=now),
        UserTenantMembership(user_id="uid-admin-b", tenant_id="t-b", role="admin", status="active", created_at=now),
        Incident(
            incident_id="INC-IDOR-A", tenant_id="t-a", created_at=now, updated_at=now,
            first_seen=now, last_seen=now, status="OPEN", severity="HIGH",
            aggregate_score=0.85, source_ip="10.10.1.5", primary_threat_type="NETWORK", event_count=1,
        ),
        Incident(
            incident_id="INC-LEGACY", tenant_id=None, created_at=now, updated_at=now,
            first_seen=now, last_seen=now, status="OPEN", severity="LOW",
            aggregate_score=0.2, source_ip="10.99.99.1", primary_threat_type="NETWORK", event_count=0,
        ),
        ThreatEvent(
            tenant_id="t-a", incident_id="INC-IDOR-A", severity="HIGH",
            threat_score=85, threat_type="NETWORK", source_ip="10.10.1.5", timestamp=now,
        ),
    ])
    db.commit()
    return engine, db


def test_legacy_incident_and_events_enforce_tenant_isolation():
    eng, db = _setup()
    app.dependency_overrides[get_db] = lambda: (yield db)
    client = TestClient(app)
    tokens = {
        "tok-a": {"uid": "uid-a", "email": "a@test.io", "role": "analyst"},
        "tok-b": {"uid": "uid-b", "email": "b@test.io", "role": "analyst"},
    }
    from app.security.rbac import Role
    role_map = {
        "a@test.io": Role.ANALYST,
        "b@test.io": Role.ANALYST,
        "admin-b@test.io": Role.ADMIN,
    }
    try:
        with (
            patch("app.security.firebase_auth.is_firebase_ready", return_value=True),
            patch("app.security.firebase_auth.verify_firebase_token", side_effect=lambda t: tokens.get(t)),
            patch("app.security.rbac.get_user_role", side_effect=lambda e: role_map.get(e, Role.VIEWER)),
            patch("app.middleware.rate_limit.RateLimitMiddleware._check_rate_limit", new=AsyncMock(return_value=(True, 60, 0))),
        ):
            # Same-tenant access succeeds
            assert client.get("/api/incidents/INC-IDOR-A", headers={"Authorization": "Bearer tok-a"}).status_code == 200
            ev_ok = client.get("/api/incidents/INC-IDOR-A/events", headers={"Authorization": "Bearer tok-a"})
            assert ev_ok.status_code == 200
            assert len(ev_ok.json()["events"]) == 1

            # Cross-tenant access blocked with 403 (zero leakage)
            r_inc = client.get("/api/incidents/INC-IDOR-A", headers={"Authorization": "Bearer tok-b"})
            assert r_inc.status_code == 403
            assert "10.10.1.5" not in r_inc.text

            r_ev = client.get("/api/incidents/INC-IDOR-A/events", headers={"Authorization": "Bearer tok-b"})
            assert r_ev.status_code == 403
            assert "10.10.1.5" not in r_ev.text

            # Missing incident returns 404
            assert client.get("/api/incidents/INC-MISSING", headers={"Authorization": "Bearer tok-a"}).status_code == 404

            # Unassigned legacy incident remains accessible
            assert client.get("/api/incidents/INC-LEGACY", headers={"Authorization": "Bearer tok-a"}).status_code == 200

            # Cross-tenant decision attestation blocked with 403 by tenant check
            ev_id = db.query(ThreatEvent).filter(ThreatEvent.tenant_id == "t-a").first().id
            r_att = client.post(
                f"/api/decision/{ev_id}/attest",
                json={"decision": "FALSE_POSITIVE", "notes": "spoof attempt"},
                headers={"Authorization": "Bearer tok-b", "X-Tenant-ID": "t-a"},
            )
            assert r_att.status_code == 403

            # Cross-tenant analytics outcome blocked with 403 by tenant check and zero DB mutation
            from app.db.models import DecisionOutcome
            r_out = client.post(
                "/api/analytics/outcome",
                json={"event_id": ev_id, "outcome": "FALSE_POSITIVE", "notes": "spoof"},
                headers={"Authorization": "Bearer tok-b", "X-Tenant-ID": "t-a"},
            )
            assert r_out.status_code == 403
            assert db.query(DecisionOutcome).filter(DecisionOutcome.event_id == ev_id).count() == 0

            # Same-tenant analytics outcome succeeds
            r_out_ok = client.post(
                "/api/analytics/outcome",
                json={"event_id": ev_id, "outcome": "CONFIRMED_THREAT", "notes": "verified"},
                headers={"Authorization": "Bearer tok-a"},
            )
            assert r_out_ok.status_code == 200
            assert db.query(DecisionOutcome).filter(DecisionOutcome.event_id == ev_id).count() == 1

            # Cross-tenant scenario simulation blocked with 403 by tenant check (admin of Tenant B)
            tokens["tok-admin-b"] = {"uid": "uid-admin-b", "email": "admin-b@test.io", "role": "admin"}
            r_sim = client.post(
                f"/api/scenarios/simulate/{ev_id}",
                headers={"Authorization": "Bearer tok-admin-b", "X-Tenant-ID": "t-a"},
            )
            assert r_sim.status_code == 403

            # Analytics performance fails closed without X-Tenant-ID and scopes strictly per workspace
            assert client.get("/api/analytics/performance", headers={"Authorization": "Bearer tok-a"}).status_code == 403
            perf_a = client.get("/api/analytics/performance", headers={"Authorization": "Bearer tok-a", "X-Tenant-ID": "t-a"})
            perf_b = client.get("/api/analytics/performance", headers={"Authorization": "Bearer tok-b", "X-Tenant-ID": "t-b"})
            assert perf_a.status_code == 200 and perf_a.json()["recent_sample_size"] == 1
            assert perf_b.status_code == 200 and perf_b.json()["accuracy"] == 0
            assert client.get("/api/analytics/performance", headers={"Authorization": "Bearer tok-b", "X-Tenant-ID": "t-a"}).status_code == 403

            # /api/history fails closed without X-Tenant-ID and scopes strictly to authenticated tenant
            assert client.get("/api/history", headers={"Authorization": "Bearer tok-a"}).status_code == 403
            hist_a = client.get("/api/history", headers={"Authorization": "Bearer tok-a", "X-Tenant-ID": "t-a"})
            hist_b = client.get("/api/history", headers={"Authorization": "Bearer tok-b", "X-Tenant-ID": "t-b"})
            assert hist_a.status_code == 200 and len(hist_a.json()) == 1
            assert hist_b.status_code == 200 and len(hist_b.json()) == 0

            # get_system_stats scopes counts by tenant_id
            from app.db.crud import get_system_stats
            assert get_system_stats(db, tenant_id="t-a")["threats_count"] == 1
            assert get_system_stats(db, tenant_id="t-b")["threats_count"] == 0
    finally:
        app.dependency_overrides.clear()
        db.close()
        eng.dispose()
