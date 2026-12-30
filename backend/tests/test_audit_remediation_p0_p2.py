"""Regression tests for P0-P2 remediation findings (BE-001 through BE-013)."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.agents.orchestration_agent import OrchestrationAgent
from app.agents.phishing_agent import PhishingAgent
from app.core.audit_logger import Auditor
from app.core.canonical_evidence import adapt_auth_evidence, adapt_http_evidence
from app.core.evidence_chain import EvidenceChain
from app.db.crud import save_threat_event
from app.db.models import AuditLog, Tenant, ThreatEvent, UserTenantMembership
from app.security.tenant_context import TenantAccessError, resolve_ingestion_tenant
from app.websocket_manager import ConnectionManager


def test_be001_resolve_ingestion_tenant_and_audit_metadata(db_session, monkeypatch):
    t1 = Tenant(id="t-remed-1", name="Org 1", slug="org-remed-1", tenant_type="organization", is_active=True)
    db_session.add(t1)
    db_session.add(UserTenantMembership(user_id="uid-analyst", tenant_id="t-remed-1", role="analyst", status="active"))
    db_session.commit()

    req = SimpleNamespace(
        state=SimpleNamespace(user={"uid": "uid-analyst", "email": "analyst@cyberai.io", "role": "analyst"}),
        headers={"x-tenant-id": "t-remed-1"},
        url=SimpleNamespace(path="/api/analyze"),
        client=SimpleNamespace(host="127.0.0.1"),
    )
    ctx = resolve_ingestion_tenant(req, db_session)
    assert ctx is not None and ctx.tenant_id == "t-remed-1"
    assert req.state.user["tenant_id"] == "t-remed-1"

    meta = Auditor.capture_metadata(req)
    assert meta["tenant_id"] == "t-remed-1"

    # Unauthorized tenant must raise 403
    bad_req = SimpleNamespace(
        state=SimpleNamespace(user={"uid": "uid-analyst", "email": "analyst@cyberai.io", "role": "analyst"}),
        headers={"x-tenant-id": "t-other"},
        url=SimpleNamespace(path="/api/analyze"),
        client=SimpleNamespace(host="127.0.0.1"),
    )
    with pytest.raises(TenantAccessError) as exc_info:
        resolve_ingestion_tenant(bad_req, db_session)
    assert exc_info.value.status_code == 403

    # Missing tenant in production must fail closed (403)
    monkeypatch.setattr("app.config.settings.settings.ENVIRONMENT", "production")
    missing_req = SimpleNamespace(
        state=SimpleNamespace(user={"uid": "uid-analyst", "email": "analyst@cyberai.io", "role": "analyst"}),
        headers={},
        url=SimpleNamespace(path="/api/analyze"),
        client=SimpleNamespace(host="127.0.0.1"),
    )
    with pytest.raises(TenantAccessError) as exc_info:
        resolve_ingestion_tenant(missing_req, db_session)
    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_be002_websocket_requires_tenant_and_isolates_rooms():
    mgr = ConnectionManager()
    ws_a = AsyncMock()
    ws_b = AsyncMock()
    await mgr.connect(ws_a, {"email": "a@t.test", "uid": "u1", "role": "analyst"}, tenant_id="tenant-a")
    await mgr.connect(ws_b, {"email": "b@t.test", "uid": "u2", "role": "analyst"}, tenant_id="tenant-b")

    # Unscoped broadcast must raise ValueError
    with pytest.raises(ValueError, match="tenant_id"):
        await mgr.broadcast({"severity": "HIGH"})

    # Scoped send reaches only matching tenant room
    await mgr._send_local_text('{"event":"secret"}', tenant_id="tenant-a")
    ws_a.send_text.assert_awaited_once()
    ws_b.send_text.assert_not_awaited()

    # Unscoped local send is refused (never fans out)
    ws_a.send_text.reset_mock()
    await mgr._send_local_text('{"event":"global"}', tenant_id=None)
    ws_a.send_text.assert_not_awaited()
    ws_b.send_text.assert_not_awaited()


@pytest.mark.asyncio
async def test_be003_orchestration_handles_none_model_agreement():
    orch = OrchestrationAgent()
    for sev in ("HIGH", "CRITICAL"):
        res = await orch.orchestrate(
            threat_score=85,
            severity=sev,
            confidence=0.5,
            temporal_risk="LOW",
            model_agreement=None,
            explain_mode_requested="fast",
        )
        assert res["final_severity"] in ("HIGH", "CRITICAL")
        assert res["explain_mode"] == "FAST_XAI"


def test_be004_async_malware_scan_returns_501(client, auth_headers):
    resp = client.post(
        "/api/malware/scan/async",
        files={"file": ("sample.bin", b"hello", "application/octet-stream")},
        headers=auth_headers("analyst-token"),
    )
    assert resp.status_code == 501


def test_be005_phishing_url_default_and_candidate_gate(monkeypatch):
    monkeypatch.delenv("PHISHING_URL_MODEL_VERSION", raising=False)
    monkeypatch.delenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", raising=False)
    assert PhishingAgent()._url_model_pref == "core8_lgbm_v1"

    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "phreshphish_lex20_v1")
    monkeypatch.setenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", "0")
    assert PhishingAgent()._url_model_pref == "core8_lgbm_v1"

    monkeypatch.setenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", "1")
    assert PhishingAgent()._url_model_pref == "phreshphish_lex20_v1"


def test_be008_evidence_chain_respects_limit_and_reports_partial(db_session):
    for i in range(3):
        save_threat_event(
            db_session,
            {
                "threat_score": 20 + i,
                "severity": "LOW",
                "action": "ALLOW",
                "source_ip": "10.0.0.1",
                "request_id": f"req-chain-{i}",
                "individual_scores": {"network_score": 0.2},
            },
        )
    report = EvidenceChain.verify_event_integrity(db_session, limit=2)
    assert report["status"] == "PARTIAL"
    assert report["verified_records"] == 2
    assert report["total_records"] == 3
    assert report["complete_chain_verified"] is False
    assert report["algorithm"] == "SHA-256"

    full = EvidenceChain.verify_event_integrity(db_session, limit=10)
    assert full["status"] == "VERIFIED"
    assert full["complete_chain_verified"] is True

    seal = EvidenceChain.calculate_chain_seal({"source_ip": "10.0.0.1", "narrative": "test", "chain": [], "confidence": 0.5})
    assert len(seal) == 64


def test_be010_phishing_act_separates_url_and_email_thresholds():
    agent = PhishingAgent()
    res = agent.act({
        "status": "MALICIOUS",
        "url_threat": None,
        "email_threat": 0.60,
        "url_threshold": 0.78,
        "email_threshold": 0.50,
    })
    assert res["action"] == "ALERT_USER"


def test_be012_auth_and_http_canonical_evidence_adapters():
    auth_ev = adapt_auth_evidence({"threat_score": 0.8, "status": "SUSPICIOUS", "source_ip": "10.0.0.5", "reason": "brute_force"})
    assert auth_ev.source_module == "auth"
    assert auth_ev.risk_score == 0.8
    assert auth_ev.verdict == "malicious"

    http_ev = adapt_http_evidence({"threat_score": 0.9, "status": "MALICIOUS", "path": "/login", "reason": "sqli"})
    assert http_ev.source_module == "http"
    assert http_ev.risk_score == 0.9
    assert http_ev.verdict == "malicious"


def test_be013_audit_log_model_has_tenant_fk():
    fks = list(AuditLog.__table__.c.tenant_id.foreign_keys)
    assert len(fks) == 1
    assert fks[0].target_fullname == "tenants.id"
    assert fks[0].ondelete == "RESTRICT"


def test_be005_blocked_authorization_gate_overrides_candidate_env(monkeypatch):
    import app.agents.phishing_agent as pa

    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "phreshphish_lex20_v1")
    monkeypatch.setenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", "1")
    monkeypatch.setattr(pa, "_check_authorization_gate", lambda track_id: "BLOCKED")
    booster, scaler, thr = pa._load_lex20_lgbm()
    assert booster is None and scaler is None and thr is None

