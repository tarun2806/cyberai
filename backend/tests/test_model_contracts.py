"""Reusable model contract, checksum, and artifact-loading tests across all CyberAI model families."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "artifacts" / "artifacts_manifest.json"
URL_CAND_MANIFEST = REPO_ROOT / "artifacts" / "models" / "phishing_url" / "model_manifest.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_all_27_production_artifacts_exist_and_match_sha256():
    manifest = json.loads(MANIFEST_PATH.read_text())
    entries = manifest["artifacts"]
    assert len(entries) == 27
    for entry in entries:
        p = REPO_ROOT / "artifacts" / entry["subfolder"] / entry["filename"]
        assert p.exists(), f"Missing production artifact: {p}"
        assert _sha256(p) == entry["sha256"], f"SHA-256 mismatch: {entry['filename']}"


def test_production_scaler_feature_contracts():
    url_scaler = joblib.load(REPO_ROOT / "artifacts" / "scalers" / "phishing_url_scaler_v2.pkl")
    assert url_scaler.n_features_in_ == 8
    assert list(url_scaler.feature_names_in_) == [
        "url_length",
        "digit_count",
        "special_count",
        "has_at",
        "has_dash",
        "has_dot",
        "has_double_slash",
        "entropy",
    ]

    email_vec = joblib.load(REPO_ROOT / "artifacts" / "scalers" / "phishing_email_tfidf_v2.pkl")
    assert len(email_vec.vocabulary_) == 41

    net_scaler = joblib.load(REPO_ROOT / "artifacts" / "scalers" / "network_scaler_2026_08_12.pkl")
    assert net_scaler.n_features_in_ == 78

    mal_scaler = joblib.load(REPO_ROOT / "artifacts" / "scalers" / "malware_scaler_2026_08.pkl")
    assert mal_scaler.n_features_in_ == 2381


@pytest.mark.skipif(not URL_CAND_MANIFEST.exists(), reason="Core-8 phishing URL candidates not trained yet")
def test_retrained_core8_phishing_url_native_artifacts_and_determinism():
    import lightgbm as lgb
    import xgboost as xgb

    data = json.loads(URL_CAND_MANIFEST.read_text())
    assert data["feature_contract_version"] == "phishing_url_core8_v1"
    assert len(data["features"]) == 8
    assert data["label_mapping"] == {"0": "legitimate", "1": "phishing"}

    base = URL_CAND_MANIFEST.parent
    for art in data["artifacts"]:
        p = base / art["name"]
        assert p.exists(), f"Missing candidate artifact: {p}"
        assert _sha256(p) == art["sha256"], f"Checksum mismatch: {art['name']}"

    scaler = joblib.load(base / "phishing_url_core8_scaler_v1.joblib")
    sample = np.array([[48, 3, 7, 0, 1, 2, 1, 3.85]], dtype=float)
    X_s = scaler.transform(sample)

    # LightGBM native booster
    booster = lgb.Booster(model_file=str(base / "phishing_url_core8_lgbm_v1.txt"))
    p_lgb = booster.predict(X_s)
    assert p_lgb.shape == (1,) and np.isfinite(p_lgb[0]) and 0.0 <= p_lgb[0] <= 1.0
    assert np.isclose(p_lgb[0], booster.predict(X_s)[0], atol=1e-12)

    # XGBoost native JSON booster
    xgb_booster = xgb.Booster()
    xgb_booster.load_model(str(base / "phishing_url_core8_xgb_v1.json"))
    p_xgb = xgb_booster.predict(xgb.DMatrix(X_s))
    assert p_xgb.shape == (1,) and np.isfinite(p_xgb[0]) and 0.0 <= p_xgb[0] <= 1.0
    assert np.isclose(p_xgb[0], xgb_booster.predict(xgb.DMatrix(X_s))[0], atol=1e-12)

    # RandomForest joblib
    rf_mod = joblib.load(base / "phishing_url_core8_rf_v1.joblib")
    p_rf = rf_mod.predict_proba(X_s)[:, 1]
    assert p_rf.shape == (1,) and np.isfinite(p_rf[0]) and 0.0 <= p_rf[0] <= 1.0


def test_phishing_agent_core8_canonical_label_orientation(monkeypatch):
    """Regression test proving 0=legitimate, 1=phishing and explicit scheme-less policy."""
    import asyncio
    from app.agents.phishing_agent import PhishingAgent

    monkeypatch.setenv("PHISHING_URL_MODEL_VERSION", "core8_lgbm_v1")
    agent = PhishingAgent()
    legit = asyncio.run(agent.decide(agent.observe({"url": "https://www.google.com"})))
    wiki = asyncio.run(agent.decide(agent.observe({"url": "https://www.wikipedia.org"})))
    no_www_google = asyncio.run(agent.decide(agent.observe({"url": "https://google.com"})))
    phish = asyncio.run(
        agent.decide(agent.observe({"url": "http://192.168.1.1/paypal-login/verify?user=admin@bank.tk"}))
    )
    phish_query = asyncio.run(
        agent.decide(agent.observe({"url": "http://secure-login-update-account-12345.xyz/webscr?cmd=_login"}))
    )

    assert legit["model_version"] == "core8_lgbm_v1"
    assert legit["status"] == "CLEAN" and legit["url_threat"] < 0.5
    assert wiki["status"] == "CLEAN" and wiki["url_threat"] < 0.5
    # Documented PhiUSIIL dataset shortcut: 100.0% of legitimate training URLs contain '://www.'
    # vs 41.25% of phishing URLs, causing bare-apex URLs (without 'www.') to score high.
    assert no_www_google["url_threat"] >= 0.69
    assert phish["status"] == "MALICIOUS" and phish["url_threat"] >= 0.69
    assert phish_query["status"] == "MALICIOUS" and phish_query["url_threat"] >= 0.69

    # Scheme-less URLs are out-of-distribution (100% of PhiUSIIL has explicit scheme):
    # MUST return INSUFFICIENT_EVIDENCE with url_threat=None instead of false 0.999+ score.
    for schemeless_url in [
        "google.com",
        "www.google.com",
        "github.com/path",
        "paypal-verify-account-8899.tk/login?id=123",
    ]:
        r = asyncio.run(agent.decide(agent.observe({"url": schemeless_url})))
        assert r["status"] == "INSUFFICIENT_EVIDENCE", schemeless_url
        assert r["url_threat"] is None, schemeless_url
        assert r["url_scheme_warning"] == "SCHEME_LESS_URL_INPUT", schemeless_url

    # Malformed / empty inputs fail closed
    for bad in ["", "   ", None, 12345]:
        r = asyncio.run(agent.decide(agent.observe({"url": bad})))
        assert r["status"] == "invalid_input"
        assert r["url_threat"] is None


def test_phishing_agent_email_zero_vector_fails_closed():
    """Emails producing all-zero TF-IDF vectors must never return CLEAN/MALICIOUS from intercept."""
    import asyncio
    from app.agents.phishing_agent import PhishingAgent

    agent = PhishingAgent()
    res = asyncio.run(
        agent.decide(agent.observe({"email_text": "xqzvplm kjhgfds mnbvcxz qwertyuio"}))
    )
    assert res["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["email_threat"] is None
    assert res.get("email_zero_vector") is True
    assert "zero_tfidf_vector" in (res.get("explanation_reason") or "")
    assert agent.act(res)["action"] == "NO_ACTION_INVALID_INPUT"
