"""Phase 7.3 integration tests: WS evidence notifications, audit provenance, and rollback."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.canonical_evidence import CanonicalEvidence
from app.core.evidence_service import EvidenceService
from app.db.models import AuditLog, Base, CanonicalEvidenceRecord, Incident, Tenant
from app.security.tenant_context import TenantAwareAuditService
from app.websocket_manager import ConnectionManager


def _make_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)()


@pytest.mark.asyncio
async def test_ws_evidence_created_tenant_isolated_and_deduplicated():
    mgr = ConnectionManager()
    mgr.redis_mgr = MagicMock(is_alive=MagicMock(return_value=False))

    ws_a = AsyncMock()
    ws_b = AsyncMock()
    await mgr.connect(ws_a, {"email": "a@test.io", "uid": "uid-a", "role": "analyst"}, tenant_id="t-a")
    await mgr.connect(ws_b, {"email": "b@test.io", "uid": "uid-b", "role": "analyst"}, tenant_id="t-b")

    eid = await mgr.publish_evidence_created(
        tenant_id="t-a",
        evidence_id="ev-123",
        source_module="malware",
        analysis_status="COMPLETE",
        incident_id="INC-A1",
    )
    assert eid == "canonical_evidence:ev-123"
    assert ws_a.send_text.await_count == 1
    assert ws_b.send_text.await_count == 0

    # Duplicate evidence_id must be suppressed by RecentEventCache
    await mgr.publish_evidence_created(
        tenant_id="t-a",
        evidence_id="ev-123",
        source_module="malware",
        analysis_status="COMPLETE",
        incident_id="INC-A1",
    )
    assert ws_a.send_text.await_count == 1
    assert ws_b.send_text.await_count == 0


@pytest.mark.asyncio
async def test_ws_evidence_created_rejects_missing_tenant():
    mgr = ConnectionManager()
    res = await mgr.publish_evidence_created(
        tenant_id="",
        evidence_id="ev-999",
        source_module="network",
        analysis_status="COMPLETE",
    )
    assert res is None


def test_evidence_audit_trail_and_rollback_safety():
    eng, db = _make_session()
    try:
        now = datetime.utcnow()
        db.add(Tenant(id="t-a", name="Tenant A", slug="tenant-a", tenant_type="organization", is_active=True, created_at=now))
        db.add(Incident(
            incident_id="INC-A1", tenant_id="t-a", created_at=now, updated_at=now,
            first_seen=now, last_seen=now, status="OPEN", severity="HIGH",
            aggregate_score=0.8, source_ip="10.0.0.1", primary_threat_type="NETWORK", event_count=1,
        ))
        db.commit()

        svc = EvidenceService(db)
        ev = CanonicalEvidence(
            evidence_id=uuid4(),
            tenant_id="t-a",
            source_module="network",
            analysis_status="COMPLETE",
            verdict="malicious",
            severity="HIGH",
            confidence=0.75,
            risk_score=0.82,
            observed_at=datetime.now(timezone.utc),
            ingested_at=datetime.now(timezone.utc),
        )
        # Verify uncommitted persist() rolls back cleanly (caller owns transaction)
        svc.persist(ev, "t-a", incident_id="INC-A1")
        db.rollback()
        assert db.query(CanonicalEvidenceRecord).count() == 0

        # Persist, commit, then emit audit record with stable evidence_id
        rec2 = svc.persist(ev, "t-a", incident_id="INC-A1")
        db.commit()
        TenantAwareAuditService.record_event(
            "CANONICAL_EVIDENCE_PERSISTED",
            db=db,
            tenant_id="t-a",
            actor_id="uid-a",
            actor_email="a@test.io",
            resource=f"evidence:{rec2.id}",
            extra={"evidence_id": rec2.id, "incident_id": "INC-A1"},
        )
        assert db.query(CanonicalEvidenceRecord).count() == 1
        assert db.query(AuditLog).filter(AuditLog.action == "CANONICAL_EVIDENCE_PERSISTED").count() >= 1
    finally:
        db.close()
        eng.dispose()
