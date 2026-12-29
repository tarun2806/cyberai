"""Regression tests for P0 shared decision integrity, URL threshold consistency,
network missing-evidence semantics, and bounded cached malware worker health probes.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api import malware as malware_api
from app.api import network as network_api
from app.api import phishing as phishing_api
from app.db.session import get_db
from app.security.rbac import require_admin, require_analyst, require_viewer
from app.services.ember_worker_client import EmberWorkerClient


def _make_client(router, prefix: str):
    app = FastAPI()
    app.include_router(router, prefix=prefix)
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[require_viewer] = lambda: {"uid": "u1", "role": "viewer", "tenant_id": "t1"}
    app.dependency_overrides[require_analyst] = lambda: {"uid": "u1", "role": "analyst", "tenant_id": "t1"}
    app.dependency_overrides[require_admin] = lambda: {"uid": "u1", "role": "admin", "tenant_id": "t1"}
    return TestClient(app)


def test_phishing_url_scan_uses_authoritative_069_threshold():
    client = _make_client(phishing_api.router, "/api/phishing")

    mock_engine = AsyncMock()
    mock_engine.analyze_event.return_value = {
        "individual_scores": {"phishing_url_score": 0.60},
        "decision_metadata": {
            "phishing_url_threshold": 0.69,
            "phishing_url_model_version": "core8_lgbm_v1",
            "phishing_status": "CLEAN",
        },
        "confidence": 0.20,
        "explanation": {"top_features": []},
        "temporal": {"trend": "STABLE"},
    }
    with patch.object(phishing_api, "get_engine", return_value=mock_engine):
        resp = client.post("/api/phishing/scan", json={"url": "https://example.com"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] == "CLEAN"
    assert body["state"] == "MONITORING"
    assert body["decision_threshold"] == 0.69
    assert body["raw_score"] == 0.60
    assert body["model_version"] == "core8_lgbm_v1"

    mock_engine.analyze_event.return_value = {
        "individual_scores": {"phishing_url_score": 0.70},
        "decision_metadata": {
            "phishing_url_threshold": 0.69,
            "phishing_url_model_version": "core8_lgbm_v1",
            "phishing_status": "MALICIOUS",
        },
        "confidence": 0.40,
        "explanation": {"top_features": []},
        "temporal": {"trend": "STABLE"},
    }
    with patch.object(phishing_api, "get_engine", return_value=mock_engine):
        resp2 = client.post("/api/phishing/scan", json={"url": "https://evil.example"})
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["verdict"] == "PHISHING DETECTED"
    assert body2["state"] == "ALERT"


def test_network_analyze_does_not_fabricate_zero_for_missing_zeroday_score():
    client = _make_client(network_api.router, "/api/network")
    mock_engine = AsyncMock()
    mock_engine.analyze_event.return_value = {
        "status": "CLEAN",
        "individual_scores": {"network_score": 0.25, "zeroday_score": None},
        "confidence": 0.5,
        "severity": "LOW",
        "action": "Monitor",
        "explanation": {},
        "temporal": {"trend": "STABLE", "event_rate": 1},
    }
    with patch.object(network_api, "get_engine", return_value=mock_engine):
        resp = client.post("/api/network/analyze", json={"payload": {"source": "10.0.0.1"}})
    assert resp.status_code == 200
    body = resp.json()
    assert body["zeroday_score"] is None
    assert body["zeroday_evidence_available"] is False
    assert body["network_score"] == 25

    mock_engine.analyze_event.return_value["individual_scores"]["zeroday_score"] = 0.0
    with patch.object(network_api, "get_engine", return_value=mock_engine):
        resp_zero = client.post("/api/network/analyze", json={"payload": {"source": "10.0.0.1"}})
    assert resp_zero.status_code == 200
    body_zero = resp_zero.json()
    assert body_zero["zeroday_score"] == 0
    assert body_zero["zeroday_evidence_available"] is True


@pytest.mark.asyncio
async def test_ember_worker_probe_health_catches_broken_runtime_and_caches():
    with tempfile.TemporaryDirectory() as td:
        broken_script = Path(td) / "broken_worker.py"
        broken_script.write_text("import sys\nsys.exit(2)\n", encoding="utf-8")
        client_broken = EmberWorkerClient(
            worker_python=Path(sys.executable),
            worker_script=broken_script,
        )
        assert client_broken.is_available() is True  # file exists
        probe = await client_broken.probe_health(ttl_seconds=60.0)
        assert probe["healthy"] is False
        assert probe["worker_available"] is False
        assert probe["reason_code"] == "PROBE_FAILED"

        ok_script = Path(td) / "ok_worker.py"
        ok_script.write_text(
            'import json; print(json.dumps({"status":"success","feature_version":2,"feature_count":2381,"extractor_version":"ember-0.1.0"}))\n',
            encoding="utf-8",
        )
        client_ok = EmberWorkerClient(
            worker_python=Path(sys.executable),
            worker_script=ok_script,
        )
        probe_ok = await client_ok.probe_health(ttl_seconds=60.0)
        assert probe_ok["healthy"] is True
        assert probe_ok["worker_available"] is True
        assert probe_ok["reason_code"] is None
        # Cached hit preserves timestamp even after removing script
        ok_script.unlink()
        probe_cached = await client_ok.probe_health(ttl_seconds=60.0)
        assert probe_cached["healthy"] is True


def test_malware_status_endpoint_uses_runtime_health_probe():
    client = _make_client(malware_api.router, "/api/malware")
    fake_probe = AsyncMock(return_value={
        "worker_available": False,
        "healthy": False,
        "reason_code": "PROBE_FAILED",
    })
    with patch.object(malware_api.ember_worker_client, "probe_health", fake_probe), patch.object(
        malware_api, "get_extractor_status", return_value={"ready": False}
    ):
        resp = client.get("/api/malware/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["worker_health_probed"] is True
    assert body["worker_available"] is False
    assert body["status"] == "unavailable"
    assert body["reason_code"] == "PROBE_FAILED"
    assert body["policy"] == "alert_only"
