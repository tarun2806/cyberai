"""Phase 7.1 regression tests for BLK-7-001, 003, 004, 005, 006, 007, 008."""
from unittest.mock import MagicMock, patch
import joblib
import numpy as np
import pytest

from app.core.policy_engine import PolicyEngine, is_malware_containment_action
from app.core.risk_engine import RiskEngine
from app.agents.network_agent import NetworkAgent
from app.agents.phishing_agent import PhishingAgent
from app.agents.soc_agent import SOCAgent
from app.inference_engine import InferenceEngine, resolve_estimator_artifact


# --- BLK-7-001: Malware Alert-Only Policy ---
@pytest.mark.parametrize("score,severity", [
    (50, "MEDIUM"),
    (86, "HIGH"),
    (90, "HIGH"),
    (95, "CRITICAL"),
    (100, "CRITICAL"),
])
@pytest.mark.parametrize("action", [
    "TERMINATE_PROCESS_AND_QUARANTINE_FILE",
    "ISOLATE_ENDPOINT_NETWORK",
    "DELETE_FILE_AND_CLEAN",
    "KILL_PROCESS_BY_PID",
])
def test_malware_containment_denied_at_all_scores(action, score, severity):
    assert is_malware_containment_action(action) is True
    final_action, reason, _ = PolicyEngine.evaluate_action(action, score, severity)
    assert final_action == "RECOMMEND_ACTION"
    assert reason == "MALWARE_ALERT_ONLY_POLICY"


def test_non_malware_allowed_action_unaffected():
    assert is_malware_containment_action("FLAG_USER") is False
    final_action, reason, _ = PolicyEngine.evaluate_action("FLAG_USER", 50, "MEDIUM")
    assert final_action == "FLAG_USER"
    assert reason == "APPROVED_BY_POLICY"


# --- BLK-7-003: Phishing URL Feature Parity ---
@pytest.mark.parametrize("url", [
    "https://sub.example.com/a//b/c-d-e@foo.bar?x=1-2",
    "example.com/path/with-many---dashes..and..dots",
])
def test_url_feature_extractors_match_exactly(url):
    pa = PhishingAgent()
    ie = InferenceEngine()
    f_pa = pa._extract_url_features(url)
    f_ie = ie._extract_url_features_v2(url)
    assert f_pa == f_ie
    for flag in ("has_at", "has_dash", "has_dot", "has_double_slash"):
        assert f_pa[flag] in (0, 1)


# --- BLK-7-004: Dict-Packaged Fallback Unwrapping ---
def test_resolve_estimator_artifact_unwraps_real_fallback_dict():
    raw = joblib.load("artifacts/phishing/phishing_url_logistic_v2.pkl")
    resolved = resolve_estimator_artifact(raw)
    assert hasattr(resolved["model"], "predict_proba")
    assert resolved["scaler"] is not None
    assert len(resolved["features"]) == 8


def test_resolve_estimator_artifact_rejects_invalid_dict():
    with pytest.raises(ValueError):
        resolve_estimator_artifact({"scaler": None, "features": []})
    with pytest.raises(ValueError):
        resolve_estimator_artifact(None)


def test_resolve_estimator_artifact_accepts_bare_estimator():
    mock_est = MagicMock()
    mock_est.predict_proba.return_value = np.array([[0.2, 0.8]])
    resolved = resolve_estimator_artifact(mock_est)
    assert resolved["model"] is mock_est
    assert resolved["scaler"] is None
    assert resolved["features"] is None


# --- BLK-7-005: Network Missing Model Returns None (Never 0.5) ---
@pytest.mark.asyncio
async def test_network_missing_model_returns_none_scores():
    agent = NetworkAgent()
    with patch.object(agent.loader, "get_model", return_value=None):
        res = await agent.decide({"features": {"source_ip": "1.2.3.4"}, "source_ip": "1.2.3.4"})
    assert res["status"] == "FAIL_SUSPICIOUS"
    assert res["threat_score"] is None
    assert res["zeroday_score"] is None
    assert res["confidence"] is None


# --- BLK-7-006: SOCAgent Missing Auth/HTTP Never Fabricated as CLEAN ---
@pytest.mark.asyncio
async def test_soc_agent_missing_auth_and_http_are_insufficient_evidence():
    soc = SOCAgent()
    res = await soc.analyze_full_spectrum({"network": {}, "malware": {}, "phishing": {}})
    assert res["domain_results"]["auth"]["threat_score"] is None
    assert res["domain_results"]["auth"]["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["domain_results"]["http"]["threat_score"] is None
    assert res["domain_results"]["http"]["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["unified_risk_score"] is None


# --- BLK-7-007: RiskEngine Omitted Keys Treated as Unavailable ---
def test_risk_engine_omitted_keys_are_unavailable_not_zero():
    re = RiskEngine()
    res = re.calculate_risk({})
    assert res["aggregate_score"] is None
    assert res["severity"] == "INSUFFICIENT_EVIDENCE"
    assert "network" in res["unavailable_signals"]
    assert "malware" in res["unavailable_signals"]


def test_risk_engine_explicit_zero_remains_available():
    re = RiskEngine()
    res = re.calculate_risk({"network_score": 0.0})
    assert res["aggregate_score"] == 0.0
    assert "network" in res["available_signals"]
    assert "malware" in res["unavailable_signals"]


# --- BLK-7-008: PhishingAgent Missing URL Feature Fails Closed ---
@pytest.mark.asyncio
async def test_phishing_agent_missing_url_feature_fails_closed(monkeypatch):
    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "legacy_v2")
    agent = PhishingAgent()
    mock_model = MagicMock()
    mock_scaler = MagicMock()
    mock_scaler.feature_names_in_ = [
        "url_length", "digit_count", "special_count",
        "has_at", "has_dash", "has_dot", "has_double_slash", "entropy",
    ]
    with patch.object(agent.loader, "get_model", side_effect=lambda k: mock_scaler if "scaler" in k else mock_model):
        res = await agent.decide({
            "url_features": {"url_length": 20},  # missing remaining 7 features
            "email_text": None,
            "raw_url": "https://example.com",
        })
    assert res["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["url_threat"] is None
    assert res["explanation_reason"].startswith("MISSING_REQUIRED_FEATURE:")
    mock_scaler.transform.assert_not_called()
    mock_model.predict_proba.assert_not_called()
