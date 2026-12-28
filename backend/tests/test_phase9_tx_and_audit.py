"""Phase 9 tests: atomic evidence + audit transaction ownership and hash-chain integrity."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.audit_logger import Auditor
from app.core.canonical_evidence import CanonicalEvidence
from app.core.evidence_service import EvidenceService
from app.db.models import AuditLog, Base, CanonicalEvidenceRecord, Incident, Tenant
from app.security.tenant_context import TenantAwareAuditService


def _make_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def test_evidence_and_audit_rollback_atomically_when_commit_false():
    eng, db = _make_session()
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        db.add(Tenant(id="t-p9", name="P9", slug="p9", tenant_type="organization", is_active=True, created_at=now))
        db.add(Incident(
            incident_id="INC-P9", tenant_id="t-p9", created_at=now, updated_at=now,
            first_seen=now, last_seen=now, status="OPEN", severity="HIGH",
            aggregate_score=0.8, source_ip="10.0.0.9", primary_threat_type="NETWORK", event_count=1,
        ))
        db.commit()

        svc = EvidenceService(db)
        ev = CanonicalEvidence(
            evidence_id=uuid4(),
            tenant_id="t-p9",
            source_module="network",
            analysis_status="COMPLETE",
            verdict="malicious",
            severity="HIGH",
            confidence=0.8,
            risk_score=0.85,
            observed_at=datetime.now(timezone.utc),
            ingested_at=datetime.now(timezone.utc),
        )
        rec = svc.persist(ev, "t-p9", incident_id="INC-P9")
        TenantAwareAuditService.record_event(
            "CANONICAL_EVIDENCE_PERSISTED",
            db=db,
            tenant_id="t-p9",
            actor_id="uid-p9",
            actor_email="p9@test.io",
            resource=f"evidence:{rec.id}",
            extra={"evidence_id": rec.id, "incident_id": "INC-P9"},
            commit=False,
        )
        # Roll back: BOTH evidence and audit record must disappear atomically
        db.rollback()
        assert db.query(CanonicalEvidenceRecord).count() == 0
        assert db.query(AuditLog).filter(AuditLog.action == "CANONICAL_EVIDENCE_PERSISTED").count() == 0

        # Repeat and commit: BOTH persist with intact hash chain
        rec2 = svc.persist(ev, "t-p9", incident_id="INC-P9")
        TenantAwareAuditService.record_event(
            "CANONICAL_EVIDENCE_PERSISTED",
            db=db,
            tenant_id="t-p9",
            actor_id="uid-p9",
            actor_email="p9@test.io",
            resource=f"evidence:{rec2.id}",
            extra={"evidence_id": rec2.id, "incident_id": "INC-P9"},
            commit=False,
        )
        db.commit()
        assert db.query(CanonicalEvidenceRecord).count() == 1
        assert db.query(AuditLog).filter(AuditLog.action == "CANONICAL_EVIDENCE_PERSISTED").count() == 1
        integrity = Auditor.verify_integrity(db)
        assert integrity["status"] == "SECURE"
        assert integrity["tampered_count"] == 0
    finally:
        db.close()
        eng.dispose()
