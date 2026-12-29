"""Phase 22 focused tests for EvidenceChain canonical timestamp & integrity verification."""
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.evidence_chain import EvidenceChain
from app.db.crud import save_threat_event
from app.db.models import Base, ThreatEvent


def _make_db():
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=eng)
    db = sessionmaker(autocommit=False, autoflush=False, bind=eng)()
    return eng, db


def test_canonical_timestamp_handles_microseconds_aware_naive_none_and_invalid():
    ts_zero = datetime(2026, 12, 29, 10, 0, 0, 0)
    ts_micro = datetime(2026, 12, 29, 10, 0, 0, 123456)
    ts_aware = datetime(2026, 12, 29, 10, 0, 0, 654321, tzinfo=timezone.utc)

    assert EvidenceChain.canonical_timestamp(ts_zero) == "2026-12-29T10:00:00.000"
    assert EvidenceChain.canonical_timestamp(ts_micro) == "2026-12-29T10:00:00.123"
    assert EvidenceChain.canonical_timestamp(ts_aware) == "2026-12-29T10:00:00.654+00:00"
    assert EvidenceChain.canonical_timestamp(None) is None
    assert EvidenceChain.canonical_timestamp("2026-12-29T10:00:00.123") == "2026-12-29T10:00:00.123"
    with pytest.raises(ValueError, match="Invalid event timestamp"):
        EvidenceChain.canonical_timestamp(12345)


def test_event_hash_creation_and_verification_agree_with_sub_ms_timestamps():
    eng, db = _make_db()
    try:
        # Empty chain verifies cleanly
        assert EvidenceChain.verify_event_integrity(db)["status"] == "VERIFIED"

        t1 = datetime(2026, 12, 29, 12, 0, 0, 123456)
        t2 = datetime(2026, 12, 29, 12, 0, 1, 987654)
        save_threat_event(db, {
            "timestamp": t1, "threat_score": 40, "severity": "LOW",
            "source_ip": "10.0.0.1", "request_id": "req-1", "individual_scores": {"net": 0.4},
            "tenant_id": "t-a",
        })
        save_threat_event(db, {
            "timestamp": t2, "threat_score": 80, "severity": "HIGH",
            "source_ip": "10.0.0.2", "request_id": "req-2", "individual_scores": {"net": 0.8},
            "tenant_id": "t-b",
        })

        res = EvidenceChain.verify_event_integrity(db)
        assert res["status"] == "VERIFIED"
        assert res["total_events"] == 2
        assert res["issues"] == []

        # Repeated hash computation is deterministic
        h1 = EvidenceChain.calculate_event_hash({"timestamp": t1, "threat_score": 40}, "GENESIS")
        h2 = EvidenceChain.calculate_event_hash({"timestamp": t1, "threat_score": 40}, "GENESIS")
        assert h1 == h2
    finally:
        db.close()
        eng.dispose()


def test_verify_detects_tampering_broken_link_and_deletion():
    eng, db = _make_db()
    try:
        e1 = save_threat_event(db, {
            "timestamp": datetime(2026, 12, 29, 12, 0, 0, 111111),
            "threat_score": 30, "severity": "LOW", "source_ip": "10.0.0.1", "request_id": "r1",
        })
        e2 = save_threat_event(db, {
            "timestamp": datetime(2026, 12, 29, 12, 0, 1, 222222),
            "threat_score": 90, "severity": "HIGH", "source_ip": "10.0.0.2", "request_id": "r2",
        })
        assert EvidenceChain.verify_event_integrity(db)["status"] == "VERIFIED"

        # Tamper with event content
        e2.threat_score = 10
        db.commit()
        res_tampered = EvidenceChain.verify_event_integrity(db)
        assert res_tampered["status"] == "TAMPERED"
        assert any(i["error"] == "EVENT_TAMPERED" for i in res_tampered["issues"])

        # Delete genesis event -> remaining event has broken previous_hash link
        db.delete(e1)
        db.commit()
        res_deleted = EvidenceChain.verify_event_integrity(db)
        assert res_deleted["status"] == "TAMPERED"
        assert any(i["error"] == "CHAIN_BROKEN" for i in res_deleted["issues"])
    finally:
        db.close()
        eng.dispose()


def test_individual_scores_none_equals_empty_and_reordering_detected():
    ts = datetime(2026, 12, 29, 12, 0, 0, 500000)
    h_none = EvidenceChain.calculate_event_hash({"timestamp": ts, "individual_scores": None}, "GENESIS")
    h_empty = EvidenceChain.calculate_event_hash({"timestamp": ts, "individual_scores": {}}, "GENESIS")
    assert h_none == h_empty

    eng, db = _make_db()
    try:
        e1 = save_threat_event(db, {
            "timestamp": datetime(2026, 12, 29, 12, 0, 0, 100000),
            "threat_score": 20, "severity": "LOW", "source_ip": "10.0.0.1", "request_id": "ord-1",
        })
        e2 = save_threat_event(db, {
            "timestamp": datetime(2026, 12, 29, 12, 0, 1, 200000),
            "threat_score": 70, "severity": "HIGH", "source_ip": "10.0.0.2", "request_id": "ord-2",
        })
        assert EvidenceChain.verify_event_integrity(db)["status"] == "VERIFIED"

        # Swap previous_hash / event_hash order -> CHAIN_BROKEN detected
        e1.previous_hash, e2.previous_hash = e2.previous_hash, e1.previous_hash
        e1.event_hash, e2.event_hash = e2.event_hash, e1.event_hash
        db.commit()
        res = EvidenceChain.verify_event_integrity(db)
        assert res["status"] == "TAMPERED"
        assert any(i["error"] == "CHAIN_BROKEN" for i in res["issues"])
    finally:
        db.close()
        eng.dispose()
