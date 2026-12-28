"""Phase 4 Complete Multi-Tenant Security, Isolation & Integration Test Suite."""
from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.tenant import router as tenant_router
from app.core.incident_manager import IncidentManager
from app.core.incident_search import search_incidents
from app.core.soar.schemas import SOARActionRequest
from app.core.soar.service import SOARService
from app.db.models import AuditLog, Base, Incident, IncidentNote, SOARAction, ThreatEvent
from app.db.session import get_db
from app.security.tenant_context import (
    TenantAccessError,
    TenantAuthorizationService,
    TenantAwareAuditService,
    TenantMembershipService,
    TenantRole,
    TenantScopedRepository,
    resolve_tenant_context,
)
from app.websocket_manager import ConnectionManager


@pytest.fixture()
def isolated_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        TenantMembershipService.create_tenant(
            db, tenant_id="tenant-a", name="Acme", slug="acme", owner_user_id="user-a"
        )
        TenantMembershipService.create_tenant(
            db, tenant_id="tenant-b", name="Beta", slug="beta", owner_user_id="user-b"
        )
        TenantMembershipService.add_member(
            db, tenant_id="tenant-a", user_id="viewer-a", role=TenantRole.VIEWER
        )
        TenantMembershipService.add_member(
            db, tenant_id="tenant-a", user_id="revoked-a", role=TenantRole.ANALYST
        )
        TenantMembershipService.revoke_member(db, tenant_id="tenant-a", user_id="revoked-a")
        db.commit()
        yield db
    finally:
        db.close()
        engine.dispose()


def _make_test_app(db):
    app = FastAPI()

    @app.middleware("http")
    async def inject_user(request: Request, call_next):
        uid = request.headers.get("X-Test-UID")
        email = request.headers.get("X-Test-Email")
        if uid:
            request.state.user = {"uid": uid, "email": email or f"{uid}@test.local", "role": "analyst"}
        return await call_next(request)

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.include_router(tenant_router, prefix="/api/tenants")
    return app


def _seed_incident(db, inc_id: str, tenant_id: str | None, source_ip: str = "10.0.0.5", user_id: str = "victim@corp"):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    inc = Incident(
        incident_id=inc_id,
        tenant_id=tenant_id,
        created_at=now,
        updated_at=now,
        first_seen=now,
        last_seen=now,
        status="OPEN",
        severity="HIGH",
        aggregate_score=0.85,
        source_ip=source_ip,
        user_id=user_id,
        primary_threat_type="NETWORK",
        event_count=1,
    )
    db.add(inc)
    db.commit()
    return inc


# ============================================================
# 1. REST API Multi-Tenant Authentication & Isolation
# ============================================================

def test_rest_memberships_and_auth(isolated_db):
    client = TestClient(_make_test_app(isolated_db))
    assert client.get("/api/tenants/me/memberships").status_code == 401

    r = client.get("/api/tenants/me/memberships", headers={"X-Test-UID": "user-a"})
    assert r.status_code == 200
    tids = [m["tenant_id"] for m in r.json()["memberships"]]
    assert tids == ["tenant-a"]


def test_rest_idor_cross_tenant_and_legacy_null_blocked(isolated_db):
    _seed_incident(isolated_db, "INC-A1", "tenant-a")
    _seed_incident(isolated_db, "INC-B1", "tenant-b")
    _seed_incident(isolated_db, "INC-LEGACY", None)

    client = TestClient(_make_test_app(isolated_db))

    # Tenant A lists ONLY INC-A1 (never INC-B1 or INC-LEGACY)
    r = client.get("/api/tenants/tenant-a/incidents", headers={"X-Test-UID": "user-a"})
    assert r.status_code == 200
    ids = [i["incident_id"] for i in r.json()["items"]]
    assert ids == ["INC-A1"]

    # IDOR: user-a cannot fetch INC-B1 or INC-LEGACY via tenant-a path
    assert client.get("/api/tenants/tenant-a/incidents/INC-B1", headers={"X-Test-UID": "user-a"}).status_code == 404
    assert client.get("/api/tenants/tenant-a/incidents/INC-LEGACY", headers={"X-Test-UID": "user-a"}).status_code == 404

    # user-a cannot access tenant-b path at all
    assert client.get("/api/tenants/tenant-b/incidents", headers={"X-Test-UID": "user-a"}).status_code == 403

    # Revoked member denied
    assert client.get("/api/tenants/tenant-a/incidents", headers={"X-Test-UID": "revoked-a"}).status_code == 403

    # Conflicting path and X-Tenant-ID header rejected
    r_conf = client.get(
        "/api/tenants/tenant-a/incidents",
        headers={"X-Test-UID": "user-a", "X-Tenant-ID": "tenant-b"},
    )
    assert r_conf.status_code == 403


def test_rest_notes_events_audit_isolation(isolated_db):
    _seed_incident(isolated_db, "INC-A2", "tenant-a")
    _seed_incident(isolated_db, "INC-B2", "tenant-b")
    isolated_db.add(ThreatEvent(tenant_id="tenant-a", severity="HIGH", threat_score=80, threat_type="NETWORK"))
    isolated_db.add(ThreatEvent(tenant_id="tenant-b", severity="LOW", threat_score=10, threat_type="PHISHING"))
    isolated_db.add(ThreatEvent(tenant_id=None, severity="MEDIUM", threat_score=50, threat_type="MALWARE"))
    isolated_db.commit()

    client = TestClient(_make_test_app(isolated_db))

    # Viewer cannot add note
    assert client.post(
        "/api/tenants/tenant-a/incidents/INC-A2/notes",
        json={"content": "nope"},
        headers={"X-Test-UID": "viewer-a"},
    ).status_code == 403

    # Owner adds note to own incident
    r_note = client.post(
        "/api/tenants/tenant-a/incidents/INC-A2/notes",
        json={"content": "verified analyst note"},
        headers={"X-Test-UID": "user-a"},
    )
    assert r_note.status_code == 200
    note_row = isolated_db.query(IncidentNote).filter(IncidentNote.id == r_note.json()["id"]).one()
    assert note_row.tenant_id == "tenant-a"

    # Cross-tenant note blocked
    assert client.post(
        "/api/tenants/tenant-a/incidents/INC-B2/notes",
        json={"content": "cross-tenant"},
        headers={"X-Test-UID": "user-a"},
    ).status_code == 403

    # Events strictly scoped
    r_ev = client.get("/api/tenants/tenant-a/events", headers={"X-Test-UID": "user-a"})
    assert r_ev.status_code == 200
    assert len(r_ev.json()["items"]) == 1
    assert r_ev.json()["items"][0]["tenant_id"] == "tenant-a"

    # Audit log scoped & sanitized
    TenantAwareAuditService.record_event(
        "TEST_SECRET_CHECK",
        db=isolated_db,
        tenant_id="tenant-a",
        actor_id="user-a",
        extra={"password": "plaintext-password", "api_key": "sk-123", "safe": "ok"},
    )
    TenantAwareAuditService.record_event(
        "OTHER_TENANT_EVENT",
        db=isolated_db,
        tenant_id="tenant-b",
        actor_id="user-b",
    )
    r_audit = client.get("/api/tenants/tenant-a/audit", headers={"X-Test-UID": "user-a"})
    assert r_audit.status_code == 200
    items = r_audit.json()["items"]
    assert all(i["metadata"]["tenant_id"] == "tenant-a" for i in items)
    secret_rec = [i for i in items if i["action"] == "TEST_SECRET_CHECK"][0]
    assert secret_rec["metadata"]["password"] == "[REDACTED]"
    assert secret_rec["metadata"]["api_key"] == "[REDACTED]"
    assert secret_rec["metadata"]["safe"] == "ok"


# ============================================================
# 2. WebSocket Tenant Room & Broadcast Isolation
# ============================================================

class _FakeWS:
    def __init__(self):
        self.sent: list[str] = []

    async def send_text(self, text: str):
        self.sent.append(text)


def test_websocket_tenant_isolation_and_cleanup():
    async def run():
        mgr = ConnectionManager()
        ws_a = _FakeWS()
        ws_b = _FakeWS()
        ws_unscoped = _FakeWS()

        await mgr.connect(ws_a, {"uid": "u-a", "email": "a@acme.test", "role": "analyst"}, tenant_id="tenant-a")
        await mgr.connect(ws_b, {"uid": "u-b", "email": "b@beta.test", "role": "analyst"}, tenant_id="tenant-b")
        await mgr.connect(ws_unscoped, {"uid": "u-x", "email": "x@none.test", "role": "viewer"})

        # Unauthorized cross-tenant room join denied
        assert mgr.join_tenant_room(ws_a, "tenant-b") is False
        assert mgr.join_tenant_room(ws_unscoped, "tenant-a") is False
        assert mgr.join_tenant_room(ws_a, "tenant-a") is True

        # Broadcast strictly to tenant-a
        await mgr.handle_redis_event({
            "event_id": "evt-tenant-a-1",
            "tenant_id": "tenant-a",
            "payload": {"msg": "secret-a"},
        })
        assert len(ws_a.sent) == 1 and json.loads(ws_a.sent[0])["msg"] == "secret-a"
        assert ws_b.sent == []
        assert ws_unscoped.sent == []

        # Disconnect cleans up room index
        mgr.disconnect(ws_a)
        assert "tenant-a" not in mgr.tenant_rooms

    asyncio.run(run())


# ============================================================
# 3. Tenant-Aware Incident Correlation & Search Isolation
# ============================================================

def test_incident_correlation_never_merges_across_tenants(isolated_db):
    mgr = IncidentManager()
    # Legacy NULL incident with identical IP + user
    _seed_incident(isolated_db, "INC-NULL", None, source_ip="192.0.2.99", user_id="shared@example.com")

    ev_a = mgr.process_event(
        {
            "source_ip": "192.0.2.99",
            "user_email": "shared@example.com",
            "threat_score": 85,
            "severity": "HIGH",
            "threat_type": "NETWORK",
        },
        isolated_db,
        tenant_id="tenant-a",
    )
    ev_b = mgr.process_event(
        {
            "source_ip": "192.0.2.99",
            "user_email": "shared@example.com",
            "threat_score": 85,
            "severity": "HIGH",
            "threat_type": "NETWORK",
        },
        isolated_db,
        tenant_id="tenant-b",
    )

    assert ev_a["is_new"] is True
    assert ev_b["is_new"] is True
    assert ev_a["incident_id"] != ev_b["incident_id"]
    assert ev_a["incident_id"] != "INC-NULL"
    assert ev_a["tenant_id"] == "tenant-a"
    assert ev_b["tenant_id"] == "tenant-b"

    # Second event for tenant-a attaches ONLY to tenant-a incident
    ev_a2 = mgr.process_event(
        {
            "source_ip": "192.0.2.99",
            "user_email": "shared@example.com",
            "threat_score": 90,
            "severity": "CRITICAL",
            "threat_type": "NETWORK",
        },
        isolated_db,
        tenant_id="tenant-a",
    )
    assert ev_a2["incident_id"] == ev_a["incident_id"]
    assert ev_a2["is_new"] is False

    # Search scoped to tenant-a never leaks tenant-b or INC-NULL
    res = search_incidents(isolated_db, tenant_id="tenant-a")
    assert [i["incident_id"] for i in res["items"]] == [ev_a["incident_id"]]


# ============================================================
# 4. Tenant-Aware SOAR Enforcement
# ============================================================

def test_soar_cross_tenant_blocked_and_same_tenant_allowed(isolated_db, monkeypatch):
    from app.security.rbac import Role
    monkeypatch.setattr("app.core.soar.service.get_user_role", lambda _email: Role.ANALYST)

    _seed_incident(isolated_db, "INC-SA", "tenant-a", source_ip="198.51.100.10")
    _seed_incident(isolated_db, "INC-SB", "tenant-b", source_ip="198.51.100.10")

    ctx_a = resolve_tenant_context(isolated_db, {"uid": "user-a"}, "tenant-a")
    svc = SOARService()

    # Cross-tenant playbooks lookup blocked
    with pytest.raises(HTTPException) as exc:
        svc.get_available_playbooks("INC-SB", isolated_db, tenant_ctx=ctx_a)
    assert exc.value.status_code == 403

    # Cross-tenant action blocked & audited
    req = SOARActionRequest(playbook_id="IP_ISOLATION", dry_run=True)
    with pytest.raises(HTTPException) as exc2:
        asyncio.run(svc.create_action("INC-SB", req, "analyst@acme.test", isolated_db, tenant_ctx=ctx_a))
    assert exc2.value.status_code == 403
    denied_logs = isolated_db.query(AuditLog).filter(AuditLog.action == "SOAR_CROSS_TENANT_DENIED").all()
    assert len(denied_logs) == 1

    # Same-tenant dry-run succeeds and inherits tenant_id
    ok_res = asyncio.run(svc.create_action("INC-SA", req, "analyst@acme.test", isolated_db, tenant_ctx=ctx_a))
    stored = isolated_db.query(SOARAction).filter(SOARAction.action_id == ok_res.action_id).one()
    assert stored.tenant_id == "tenant-a"
    assert stored.status == "DRY_RUN"


# ============================================================
# 5. Scoped Query Performance Sanity Check (200 incidents)
# ============================================================

def test_scoped_search_latency_and_isolation_200_incidents(isolated_db):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for i in range(100):
        isolated_db.add(Incident(
            incident_id=f"PERF-A-{i}", tenant_id="tenant-a",
            created_at=now, updated_at=now, first_seen=now, last_seen=now,
            status="OPEN", severity="MEDIUM", aggregate_score=0.5, event_count=1,
        ))
        isolated_db.add(Incident(
            incident_id=f"PERF-B-{i}", tenant_id="tenant-b",
            created_at=now, updated_at=now, first_seen=now, last_seen=now,
            status="OPEN", severity="MEDIUM", aggregate_score=0.5, event_count=1,
        ))
    isolated_db.commit()

    t0 = time.perf_counter()
    res = search_incidents(isolated_db, tenant_id="tenant-a", page=1, page_size=50)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert res["total"] == 100
    assert all(i["incident_id"].startswith("PERF-A-") for i in res["items"])
    assert elapsed_ms < 1000.0
