"""Phase 3.5 — Regression & adversarial tests for strict network feature validation."""
import asyncio
import math
from unittest.mock import MagicMock, patch

import joblib
import numpy as np
import pytest

from backend.app.agents.network_agent import NetworkAgent
from backend.app.core.network_feature_validator import (
    NETWORK_FEATURE_CONTRACT_VERSION,
    NetworkFeatureValidationError,
    validate_network_features,
)

SCALER_PATH = "artifacts/scalers/network_scaler_2026_08_12.pkl"


@pytest.fixture(scope="module")
def canonical_78():
    scaler = joblib.load(SCALER_PATH)
    return list(scaler.feature_names_in_)


def _make_valid_payload(cols, value=0.0):
    return {c: value for c in cols}


def test_complete_valid_payload_with_legitimate_zeros(canonical_78):
    payload = _make_valid_payload(canonical_78, value=0)
    ordered = validate_network_features(payload, canonical_78)
    assert list(ordered.keys()) == canonical_78
    assert all(v == 0.0 and isinstance(v, float) for v in ordered.values())


def test_reordered_valid_payload_is_normalized_to_contract_order(canonical_78):
    rev = list(reversed(canonical_78))
    payload = {c: float(i) for i, c in enumerate(rev)}
    ordered = validate_network_features(payload, canonical_78)
    assert list(ordered.keys()) == canonical_78


def test_each_mandatory_feature_missing_individually(canonical_78):
    for drop_col in canonical_78:
        payload = _make_valid_payload(canonical_78)
        del payload[drop_col]
        with pytest.raises(NetworkFeatureValidationError) as exc:
            validate_network_features(payload, canonical_78)
        assert exc.value.missing_features == [drop_col]


def test_multiple_missing_and_unexpected_features(canonical_78):
    payload = _make_valid_payload(canonical_78)
    del payload[canonical_78[0]]
    del payload[canonical_78[1]]
    payload["unexpected_extra_col"] = 1.0
    with pytest.raises(NetworkFeatureValidationError) as exc:
        validate_network_features(payload, canonical_78)
    assert set(exc.value.missing_features) == {canonical_78[0], canonical_78[1]}
    assert exc.value.unexpected_features == ["unexpected_extra_col"]


@pytest.mark.parametrize("bad_value", [None, float("nan"), float("inf"), float("-inf"), True, False, "123", []])
def test_invalid_feature_values_rejected(canonical_78, bad_value):
    payload = _make_valid_payload(canonical_78)
    payload[canonical_78[5]] = bad_value
    with pytest.raises(NetworkFeatureValidationError) as exc:
        validate_network_features(payload, canonical_78)
    assert canonical_78[5] in exc.value.invalid_values


@pytest.mark.parametrize("bad_payload", [{}, None, [1, 2, 3], "not-a-dict"])
def test_empty_or_invalid_payload_type_rejected(canonical_78, bad_payload):
    with pytest.raises(NetworkFeatureValidationError):
        validate_network_features(bad_payload, canonical_78)


def test_allowed_metadata_keys_pass(canonical_78):
    payload = _make_valid_payload(canonical_78)
    payload["source_ip"] = "10.0.0.1"
    payload["timestamp"] = "2026-12-28T00:00:00Z"
    ordered = validate_network_features(payload, canonical_78)
    assert len(ordered) == 78
    assert "source_ip" not in ordered


def test_network_agent_fail_closed_does_not_invoke_model_or_act(canonical_78):
    mock_model = MagicMock()
    mock_scaler = MagicMock()
    mock_scaler.feature_names_in_ = np.array(canonical_78)

    agent = NetworkAgent()
    with patch.object(agent.loader, "get_model") as gm:
        def _get(name):
            if "scaler" in name:
                return mock_scaler if "zeroday" not in name else None
            return mock_model if "zeroday" not in name else None
        gm.side_effect = _get

        # Drop destination_port
        bad_feats = _make_valid_payload(canonical_78)
        del bad_feats["destination_port"]
        res = asyncio.run(agent.decide({"features": bad_feats, "source_ip": "10.0.0.5"}))

        assert res["status"] == "invalid_input"
        assert res["prediction"] is None
        assert res["risk_score"] is None
        assert res["threat_score"] is None
        assert res["feature_contract_version"] == NETWORK_FEATURE_CONTRACT_VERSION
        assert "destination_port" in res["validation_errors"]["missing_features"]
        mock_model.decision_function.assert_not_called()
        mock_scaler.transform.assert_not_called()

        act_res = agent.act(res)
        assert act_res["action"] == "NO_ACTION_INVALID_INPUT"


def test_network_agent_accepts_valid_78_feature_payload(canonical_78):
    real_scaler = joblib.load(SCALER_PATH)
    mock_model = MagicMock()
    mock_model.decision_function.return_value = np.array([0.2])

    agent = NetworkAgent()
    with patch.object(agent.loader, "get_model") as gm:
        def _get(name):
            if "zeroday" in name:
                return None
            return real_scaler if "scaler" in name else mock_model
        gm.side_effect = _get

        valid_feats = _make_valid_payload(canonical_78, value=0.0)
        res = asyncio.run(agent.decide({"features": valid_feats, "source_ip": "10.0.0.5"}))
        assert res.get("status") != "invalid_input"
        assert isinstance(res["threat_score"], float)
        assert math.isfinite(res["threat_score"])
        mock_model.decision_function.assert_called_once()


@pytest.mark.parametrize("bad_score", ["MISSING", None, float("nan"), float("inf"), -0.1, 1.5, True])
def test_network_analyze_api_never_defaults_missing_or_invalid_score_to_zero(bad_score):
    from unittest.mock import AsyncMock
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.network import router
    from app.db.session import get_db
    from app.security.rbac import require_analyst, require_viewer

    eng = MagicMock()
    scores = {} if bad_score == "MISSING" else {"network_score": bad_score}
    eng.analyze_event = AsyncMock(return_value={
        "individual_scores": scores,
        "confidence": float("nan") if isinstance(bad_score, float) else 0.5,
        "explanation": {},
        "timestamp": "2026-12-29T00:00:00Z",
    })
    app = FastAPI()
    app.dependency_overrides[require_analyst] = lambda: None
    app.dependency_overrides[require_viewer] = lambda: None
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.include_router(router, prefix="/api/network")

    with patch("app.api.network.get_engine", return_value=eng):
        client = TestClient(app)
        resp = client.post("/api/network/analyze", json={"payload": {"destination_port": 443}})
    assert resp.status_code == 200
    body = resp.json()
    assert body["threat_score"] is None
    assert body["network_score"] is None
    assert body["confidence"] is None
    assert body["state"] == "UNAVAILABLE"
    assert body["evidence_availability"] == "UNAVAILABLE"
    assert body["decision_class"] == "INSUFFICIENT_EVIDENCE"
    assert body["automated_action_eligible"] is False


def test_network_analyze_api_preserves_genuine_zero_score():
    from unittest.mock import AsyncMock
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.network import router
    from app.db.session import get_db
    from app.security.rbac import require_analyst, require_viewer

    eng = MagicMock()
    eng.analyze_event = AsyncMock(return_value={
        "individual_scores": {"network_score": 0.0, "zeroday_score": 0.0},
        "confidence": 1.0,
        "severity": "NORMAL",
        "action": "Monitor",
        "explanation": {},
        "timestamp": "2026-12-29T00:00:00Z",
    })
    app = FastAPI()
    app.dependency_overrides[require_analyst] = lambda: None
    app.dependency_overrides[require_viewer] = lambda: None
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.include_router(router, prefix="/api/network")

    with patch("app.api.network.get_engine", return_value=eng):
        client = TestClient(app)
        resp = client.post("/api/network/analyze", json={"payload": {"destination_port": 443}})
    assert resp.status_code == 200
    body = resp.json()
    assert body["threat_score"] == 0
    assert body["network_score"] == 0
    assert body["evidence_availability"] == "AVAILABLE"
    assert body["automated_action_eligible"] is False
