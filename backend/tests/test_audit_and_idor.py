"""Phase 6.3 — Audit Hash-Chain Integrity & Tenant Isolation Verification."""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.audit_logger import Auditor
from app.db.crud import create_audit_log
from app.db.models import AuditLog, Base
from app.security.tenant_context import TenantAwareAuditService


def _db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)(), engine


def test_audit_chain_detects_tenant_metadata_tampering():
    db, engine = _db()
    try:
        TenantAwareAuditService.record_event(
            "INCIDENT_CREATED", db=db, tenant_id="tenant-a", actor_id="u-a", resource="inc:1"
        )
        # Non-tenant system/user-level event coexists cleanly in the chain
        create_audit_log(db, {
            "user_id": "u-sys", "user_email": "sys@local", "action": "USER_SETTINGS_UPDATED",
            "resource": "/api/settings", "ip_address": "127.0.0.1", "success": True, "metadata": {},
        })
        TenantAwareAuditService.record_event(
            "INCIDENT_CREATED", db=db, tenant_id="tenant-b", actor_id="u-b", resource="inc:2"
        )

        # Clean chain verifies SECURE
        report = Auditor.verify_integrity(db)
        assert report["status"] == "SECURE"
        assert report["total_records"] == 3
        assert report["tampered_count"] == 0

        # Tampering with metadata["tenant_id"] MUST break SHA-256 verification
        row = db.query(AuditLog).order_by(AuditLog.id).first()
        tampered_meta = dict(row.metadata_)
        tampered_meta["tenant_id"] = "tenant-b"
        row.metadata_ = tampered_meta
        db.commit()

        after = Auditor.verify_integrity(db)
        assert after["status"] == "TAMPERED"
        assert after["tampered_count"] >= 1
        assert any(i["error"] == "ENTRY_MODIFIED" and i["id"] == row.id for i in after["issues"])
    finally:
        db.close()
        engine.dispose()


def test_audit_chain_previous_hash_continuity():
    db, engine = _db()
    try:
        for i in range(5):
            TenantAwareAuditService.record_event(
                f"EVENT_{i}", db=db, tenant_id="tenant-a", actor_id="u-a", resource=f"r:{i}"
            )
        rows = db.query(AuditLog).order_by(AuditLog.id).all()
        assert rows[0].previous_hash == "GENESIS"
        for prev, curr in zip(rows, rows[1:]):
            assert curr.previous_hash == prev.entry_hash
        assert Auditor.verify_integrity(db)["status"] == "SECURE"
    finally:
        db.close()
        engine.dispose()
