"""Tests for feature-flagged PhreshPhish Lex-20 URL model integration and rollback."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agents.phishing_agent import _LEX20_COLS, PhishingAgent


@pytest.mark.asyncio
async def test_default_flag_is_production_core8_lgbm_v1(monkeypatch):
    monkeypatch.delenv("PHISHING_URL_MODEL_VERSION", raising=False)
    monkeypatch.delenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", raising=False)
    agent = PhishingAgent()
    obs = agent.observe({"url": "https://www.example.com"})
    res = await agent.decide(obs)
    assert res["model_version"] == "core8_lgbm_v1"
    assert res["url_threshold"] == 0.69


@pytest.mark.asyncio
async def test_core8_lgbm_v1_available_as_explicit_rollback(monkeypatch):
    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "core8_lgbm_v1")
    agent = PhishingAgent()
    obs = agent.observe({"url": "https://www.example.com"})
    res = await agent.decide(obs)
    assert res["model_version"] == "core8_lgbm_v1"
    assert res["url_threshold"] == 0.69


@pytest.mark.asyncio
async def test_phreshphish_lex20_flag_loads_and_scores_cleanly(monkeypatch):
    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "phreshphish_lex20_v1")
    monkeypatch.setenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", "1")
    agent = PhishingAgent()

    # Exact 20-feature contract check
    feats = agent._extract_lex20_features("https://sub.example.com/path?a=1&b=2")
    assert list(feats.keys()) == _LEX20_COLS
    assert feats["is_https"] == 1.0
    assert feats["query_param_count"] == 2.0
    assert feats["subdomain_depth"] == 1.0

    # Scheme-less URL fails closed
    obs_no_scheme = agent.observe({"url": "example.com"})
    res_no_scheme = await agent.decide(obs_no_scheme)
    assert res_no_scheme["status"] == "INSUFFICIENT_EVIDENCE"
    assert res_no_scheme["model_version"] == "phreshphish_lex20_v1"
    assert res_no_scheme["url_threat"] is None

    # Scheme-present URL scores via SHA-256 verified Lex-20 model with threshold 0.78
    obs_ok = agent.observe({"url": "https://google.com"})
    res_ok = await agent.decide(obs_ok)
    assert res_ok["model_version"] == "phreshphish_lex20_v1"
    assert res_ok["url_threshold"] == 0.78
    assert isinstance(res_ok["url_threat"], float)
    assert 0.0 <= res_ok["url_threat"] <= 1.0
    assert res_ok["status"] in ("CLEAN", "MALICIOUS")


@pytest.mark.asyncio
async def test_phreshphish_lex20_fails_closed_on_hash_mismatch(monkeypatch):
    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "phreshphish_lex20_v1")
    monkeypatch.setenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", "1")
    monkeypatch.setitem(
        __import__("app.agents.phishing_agent", fromlist=["_LEX20_EXPECTED_SHA256"])._LEX20_EXPECTED_SHA256,
        "cand_phreshphish_lex20_lgbm.txt",
        "0" * 64,
    )
    agent = PhishingAgent()
    obs = agent.observe({"url": "https://example.com"})
    res = await agent.decide(obs)
    assert res["status"] == "FAIL_SUSPICIOUS"
    assert res["model_version"] == "phreshphish_lex20_v1"
    assert res["url_threat"] is None
