"""Regression tests for the CyberAI Security & Correctness Audit remediation."""
from __future__ import annotations

import hashlib
import hmac
import inspect
import json
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agents.network_agent import NetworkAgent
from app.agents.phishing_agent import PhishingAgent
from app.api import decision as decision_api
from app.config.settings import settings
from app.core.decision_narrator import ExplanationRenderer
from app.core.llm_engine import LLMEngine
from app.core.scenario_engine import ScenarioEngine
from app.db.session import get_db
from app.middleware.rate_limit import RateLimitMiddleware
from app.schemas import ThreatAnalysisResponse
from app.security.rbac import require_analyst


def test_p0_1_threat_analysis_response_accepts_none_fail_closed_fields():
    resp = ThreatAnalysisResponse(
        threat_score=None,
        severity="UNKNOWN",
        action="NO_ACTION_INVALID_INPUT",
        explanation={"reason": "missing_evidence"},
        individual_scores={
            "network_score": None,
            "malware_score": None,
            "phishing_url_score": None,
            "phishing_email_score": None,
            "zeroday_score": None,
        },
        timestamp="2026-12-29T00:00:00Z",
        confidence=None,
    )
    assert resp.threat_score is None
    assert resp.confidence is None
    assert resp.individual_scores["phishing_email_score"] is None


def test_p0_3_narrator_and_llm_fallback_do_not_claim_automated_isolation():
    rendered = ExplanationRenderer.render({"reason_codes": ["CRITICAL_THRESHOLD"]}, mode="analyst")
    assert "disabled by policy" in rendered.lower()
    assert "triggering automated mitigation" not in rendered.lower()

    engine = LLMEngine()
    mal_fb = engine._generate_simulated_advanced_response("malware alert", None, "analyst")
    net_fb = engine._generate_simulated_advanced_response("network alert", None, "analyst")
    assert "entropy: 7.8" not in mal_fb.lower()
    assert "automated isolation has been triggered" not in mal_fb.lower()
    assert "alert-only" in mal_fb.lower()
    assert "cobalt strike" not in net_fb.lower()


def test_p1_4_decision_attestation_uses_hmac_and_preserves_forensic_fields():
    fake_event = SimpleNamespace(
        id=42,
        tenant_id=None,
        event_hash="abc123",
        action="RECOMMEND_BLOCK_SOURCE_IP",
        severity="HIGH",
        threat_score=85,
        decision_source=None,
        decision_owner_id=None,
        decision_timestamp=None,
        attestation_signature=None,
    )
    fake_db = MagicMock()
    fake_db.query.return_value.filter.return_value.first.return_value = fake_event

    app = FastAPI()
    app.include_router(decision_api.router, prefix="/api/decision")
    app.dependency_overrides[get_db] = lambda: fake_db
    app.dependency_overrides[require_analyst] = lambda: {"uid": "u1", "email": "analyst@test.local", "role": "analyst"}

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = {"uid": "u1", "email": "analyst@test.local", "role": "analyst"}
        return await call_next(request)

    with TestClient(app) as client:
        r = client.post(
            "/api/decision/42/attest",
            json={"decision": "FALSE_POSITIVE", "notes": "verified benign"},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ATTESTED"
    assert body["new_state"] == "IGNORE"
    # Forensic fields preserved immutably!
    assert fake_event.severity == "HIGH"
    assert fake_event.threat_score == 85
    # Signature is keyed HMAC-SHA256, not unkeyed SHA-256
    payload = {
        "event_id": 42,
        "event_hash": "abc123",
        "decision": "FALSE_POSITIVE",
        "user": "analyst@test.local",
        "timestamp": fake_event.decision_timestamp.isoformat(),
        "notes": "verified benign",
    }
    canon = json.dumps(payload, sort_keys=True)
    expected_hmac = hmac.new(settings.SECRET_KEY.encode("utf-8"), canon.encode("utf-8"), hashlib.sha256).hexdigest()
    plain_sha256 = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    assert body["signature"] == expected_hmac
    assert body["signature"] != plain_sha256


def test_p1_8_network_agent_observe_does_not_store_coroutine():
    agent = NetworkAgent()
    obs = agent.observe({"features": {"source_ip": "10.0.0.1"}})
    assert obs["history"] is None
    assert not inspect.iscoroutine(obs["history"])


def test_p1_9_rate_limiter_ignores_spoofed_xff_unless_trusted_proxy(monkeypatch):
    mw = RateLimitMiddleware(app=MagicMock())
    req = SimpleNamespace(
        client=SimpleNamespace(host="203.0.113.5"),
        headers={"X-Forwarded-For": "1.2.3.4", "X-Real-IP": "5.6.7.8"},
    )
    monkeypatch.delenv("TRUSTED_PROXY_IPS", raising=False)
    assert mw._get_client_ip(req) == "203.0.113.5"

    monkeypatch.setenv("TRUSTED_PROXY_IPS", "203.0.113.5")
    assert mw._get_client_ip(req) == "1.2.3.4"


def test_p1_10_scenario_engine_refuses_incomplete_and_handles_none_scores():
    eng = ScenarioEngine(inference_engine=AsyncMock())
    mal_evt = SimpleNamespace(raw_features={"malware_features_count": 2381}, source_ip="1.2.3.4")
    assert eng._reconstruct_request(mal_evt) is None

    email_evt = SimpleNamespace(raw_features={"phishing_email_length": 500}, source_ip="1.2.3.4")
    assert eng._reconstruct_request(email_evt) is None

    orig = SimpleNamespace(
        threat_score=80,
        action="ALERT",
        ai_confidence=0.7,
        timestamp=datetime(2026, 12, 29, 0, 0, 0),
    )
    out = eng._compare_outcomes(orig, {"threat_score": None, "action": "NO_ACTION_INVALID_INPUT", "confidence": None})
    assert out["status"] == "INDETERMINATE"
    assert out["delta"]["score_change"] is None


def test_p2_phishing_agent_act_aligns_with_url_threshold():
    agent = PhishingAgent()
    res = agent.act({"status": "MALICIOUS", "url_threat": 0.695, "url_threshold": 0.69})
    assert res["action"] == "ALERT_USER"
