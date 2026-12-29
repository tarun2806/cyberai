"""Phase 4.1.2 — Fail-closed regression tests for MalwareAgent and PhishingAgent."""
import asyncio
from unittest.mock import MagicMock, patch

import pytest

from backend.app.agents.malware_agent import MalwareAgent, validate_malware_features
from backend.app.agents.phishing_agent import PhishingAgent


# --- Malware fail-closed tests ---
@pytest.mark.parametrize("bad_feats", [
    None,
    {},
    {"f1": 1.0},  # missing f2
    {"f1": 1.0, "f2": 2.0, "f3": 3.0},  # extra f3
    {"f1": True, "f2": 2.0},  # bool
    {"f1": "bad", "f2": 2.0},  # str
    {"f1": float("nan"), "f2": 2.0},
    {"f1": float("inf"), "f2": 2.0},
])
def test_malware_invalid_features_never_invoke_model(bad_feats):
    agent = MalwareAgent()
    mock_model = MagicMock()
    mock_scaler = MagicMock()
    mock_scaler.feature_names_in_ = ["f1", "f2"]
    with patch.object(agent.loader, "get_model", side_effect=lambda n: mock_scaler if "scaler" in n else mock_model):
        res = asyncio.run(agent.decide({"static_features": bad_feats, "proc_id": 42}))
    assert res["status"] == "invalid_input"
    assert res["threat_score"] is None
    assert res["confidence"] is None
    mock_scaler.transform.assert_not_called()
    mock_model.predict_proba.assert_not_called()
    assert agent.act(res)["action"] == "NO_ACTION_INVALID_INPUT"


def test_malware_valid_zeros_accepted():
    agent = MalwareAgent()
    mock_model = MagicMock()
    mock_model.predict_proba.return_value = [[0.95, 0.05]]
    mock_scaler = MagicMock()
    mock_scaler.feature_names_in_ = ["f1", "f2"]
    mock_scaler.transform.return_value = [[0.0, 0.0]]
    with patch.object(agent.loader, "get_model", side_effect=lambda n: mock_scaler if "scaler" in n else mock_model):
        res = asyncio.run(agent.decide({"static_features": {"f1": 0.0, "f2": 0.0}, "proc_id": 7}))
    assert res["status"] == "CLEAN"
    assert res["threat_score"] == 0.05
    mock_model.predict_proba.assert_called_once()


# --- Phishing fail-closed tests ---
@pytest.mark.parametrize("raw", [{}, {"url": "", "email_text": "   "}, {"url": None, "email_text": None}])
def test_phishing_missing_or_empty_never_clean(raw):
    agent = PhishingAgent()
    obs = agent.observe(raw)
    res = asyncio.run(agent.decide(obs))
    assert res["status"] == "invalid_input"
    assert res["url_threat"] is None
    assert res["email_threat"] is None
    assert res["confidence"] is None
    assert agent.act(res)["action"] == "NO_ACTION_INVALID_INPUT"


def test_phishing_url_only_valid_leaves_email_none():
    agent = PhishingAgent()
    agent._url_model_pref = "legacy_v2"
    mock_model = MagicMock()
    mock_model.predict_proba.return_value = [[0.8, 0.2]]
    mock_scaler = MagicMock()
    mock_scaler.feature_names_in_ = list(agent._extract_url_features("https://example.com").keys())
    mock_scaler.transform.return_value = [[0.0] * 8]
    with patch.object(agent.loader, "get_model", side_effect=lambda n: mock_scaler if "scaler" in n else mock_model):
        obs = agent.observe({"url": "https://example.com"})
        res = asyncio.run(agent.decide(obs))
    assert res["status"] == "CLEAN"
    assert res["url_threat"] == 0.2
    assert res["email_threat"] is None


def test_phishing_email_only_valid_leaves_url_none():
    agent = PhishingAgent()
    mock_model = MagicMock()
    mock_model.predict_proba.return_value = [[0.2, 0.8]]
    mock_tfidf = MagicMock()
    mock_tfidf.transform.return_value = [[0.1]]
    with patch.object(agent.loader, "get_model", side_effect=lambda n: mock_tfidf if "tfidf" in n else mock_model):
        obs = agent.observe({"email_text": "Urgent verify your account now"})
        res = asyncio.run(agent.decide(obs))
    assert res["status"] == "MALICIOUS"
    assert res["url_threat"] is None
    assert res["email_threat"] == 0.8
