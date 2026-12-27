"""Phase 3.5.2 — Downstream fail-closed propagation tests for SOCAgent, RiskEngine & Network API."""
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.agents.soc_agent import SOCAgent
from backend.app.api import network as network_api
from backend.app.core.risk_engine import RiskEngine
from backend.app.security.rbac import require_analyst


def _invalid_network_result():
    return {
        "status": "invalid_input",
        "prediction": None,
        "risk_score": None,
        "threat_score": None,
        "zeroday_score": None,
        "confidence": 0.0,
        "validation_errors": {
            "error": "network_feature_contract_violation",
            "missing_features": ["destination_port"],
            "unexpected_features": [],
            "invalid_values": {},
            "feature_contract_version": "cicids_prod_78_v1",
        },
        "model_version": "network_isolation_forest_2026_08_12",
        "feature_contract_version": "cicids_prod_78_v1",
    }


def test_risk_engine_excludes_none_without_zero_fabrication():
    engine = RiskEngine()
    res = engine.calculate_risk({
        "network_score": None,
        "zeroday_score": None,
        "malware_score": 0.0,
        "phishing_url_score": 0.0,
        "phishing_email_score": 0.0,
        "auth_score": 0.0,
        "http_score": 0.0,
    })
    assert "network" in res["unavailable_signals"]
    assert "zeroday" in res["unavailable_signals"]
    assert "network" not in res["available_signals"]
    assert res["aggregate_score"] == 0.0


def test_risk_engine_all_unavailable_returns_insufficient_evidence():
    engine = RiskEngine()
    res = engine.calculate_risk({
        "network_score": None,
        "zeroday_score": None,
        "malware_score": None,
        "phishing_score": None,
        "auth_score": None,
        "http_score": None,
    })
    assert res["aggregate_score"] is None
    assert res["severity"] == "INSUFFICIENT_EVIDENCE"
    assert res["is_actionable"] is False


def test_soc_agent_invalid_network_no_typeerror_no_action():
    soc = SOCAgent()
    with (
        patch.object(soc.phishing_agent, "observe", return_value={}),
        patch.object(soc.phishing_agent, "decide", new=AsyncMock(return_value={"url_threat": 0.1, "email_threat": 0.0})),
        patch.object(soc.malware_agent, "observe", return_value={}),
        patch.object(soc.malware_agent, "decide", new=AsyncMock(return_value={"threat_score": 0.1})),
        patch.object(soc.network_agent, "observe", return_value={"features": {}}),
        patch.object(soc.network_agent, "decide", new=AsyncMock(return_value=_invalid_network_result())),
    ):
        res = asyncio.run(soc.analyze_full_spectrum({"network": {}}))
        assert res["status"] == "PARTIAL_ANALYSIS"
        assert res["network_analysis_available"] is False
        assert res["domain_results"]["network"]["analysis_available"] is False
        assert res["domain_results"]["network"]["risk_contribution"] is None
        assert "network" in res["unavailable_signals"]
        assert not any(a["target"] == "network" for a in res["action_plan"])


def test_soc_agent_valid_malware_plus_invalid_network_still_processable():
    soc = SOCAgent()
    with (
        patch.object(soc.phishing_agent, "observe", return_value={}),
        patch.object(soc.phishing_agent, "decide", new=AsyncMock(return_value={"url_threat": 0.8, "email_threat": 0.1})),
        patch.object(soc.malware_agent, "observe", return_value={}),
        patch.object(soc.malware_agent, "decide", new=AsyncMock(return_value={"threat_score": 0.92})),
        patch.object(soc.network_agent, "observe", return_value={"features": {}}),
        patch.object(soc.network_agent, "decide", new=AsyncMock(return_value=_invalid_network_result())),
    ):
        res = asyncio.run(soc.analyze_full_spectrum({"network": {}}))
        assert res["status"] == "PARTIAL_ANALYSIS"
        assert res["network_analysis_available"] is False
        assert any(a["target"] == "malware" for a in res["action_plan"])
        assert not any(a["target"] == "network" for a in res["action_plan"])


def test_soc_agent_valid_network_preserves_existing_behavior():
    soc = SOCAgent()
    with (
        patch.object(soc.phishing_agent, "observe", return_value={}),
        patch.object(soc.phishing_agent, "decide", new=AsyncMock(return_value={"url_threat": 0.0, "email_threat": 0.0})),
        patch.object(soc.malware_agent, "observe", return_value={}),
        patch.object(soc.malware_agent, "decide", new=AsyncMock(return_value={"threat_score": 0.0})),
        patch.object(soc.network_agent, "observe", return_value={"features": {}}),
        patch.object(soc.network_agent, "decide", new=AsyncMock(return_value={"threat_score": 0.1, "zeroday_score": 0.05})),
    ):
        res = asyncio.run(soc.analyze_full_spectrum({"network": {}}))
        assert res["status"] == "SECURE"
        assert res["network_analysis_available"] is True
        assert res["unified_risk_score"] is not None


def _make_test_app(mock_engine):
    app = FastAPI()
    app.include_router(network_api.router, prefix="/api/network")
    app.dependency_overrides[require_analyst] = lambda: {"uid": "test", "role": "analyst"}
    app.dependency_overrides[network_api.get_db] = lambda: MagicMock()
    return app, mock_engine


def test_network_api_returns_422_on_invalid_input():
    mock_engine = MagicMock()
    mock_engine.analyze_event = AsyncMock(return_value=_invalid_network_result())
    app, _ = _make_test_app(mock_engine)
    client = TestClient(app)
    with patch.object(network_api, "get_engine", return_value=mock_engine):
        resp = client.post("/api/network/analyze", json={"payload": {"flow_duration": 10.0}})
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert detail["status"] == "invalid_input"
    assert detail["error"] == "network_feature_contract_violation"
    assert detail["feature_contract_version"] == "cicids_prod_78_v1"
    assert "Traceback" not in resp.text


def test_network_api_preserves_valid_response_schema():
    mock_engine = MagicMock()
    mock_engine.analyze_event = AsyncMock(return_value={
        "individual_scores": {"network_score": 0.25, "zeroday_score": 0.10},
        "severity": "LOW",
        "action": "Monitor",
        "confidence": 0.5,
        "explanation": {},
        "temporal": {"trend": "STABLE", "event_rate": 1},
    })
    app, _ = _make_test_app(mock_engine)
    client = TestClient(app)
    with patch.object(network_api, "get_engine", return_value=mock_engine):
        resp = client.post("/api/network/analyze", json={"payload": {"flow_duration": 10.0}})
    assert resp.status_code == 200
    body = resp.json()
    assert body["network_score"] == 25
    assert body["zeroday_score"] == 10
    assert body["threat_score"] == 25
