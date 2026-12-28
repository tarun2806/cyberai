"""Phase 3.5.4 — ConfidenceAgent & canonical phishing_score contract tests."""
import asyncio
from unittest.mock import AsyncMock, patch

from backend.app.agents.confidence_agent import ConfidenceAgent
from backend.app.agents.soc_agent import SOCAgent


def test_confidence_zero_available_signals_not_inflated():
    ca = ConfidenceAgent()
    res = ca.calculate_confidence({"network_score": None, "malware_score": None, "phishing_score": None})
    assert res["agreement"] is None
    assert res["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["evidence_coverage"] == 0.0
    assert res["confidence_adjustment"] < 0


def test_confidence_single_available_signal_not_inflated():
    ca = ConfidenceAgent()
    res = ca.calculate_confidence({"network_score": None, "malware_score": 0.85, "phishing_score": None})
    assert res["agreement"] is None
    assert res["status"] == "LIMITED_EVIDENCE"
    assert res["dominant_signal"] == "MALWARE"
    assert res["confidence_adjustment"] < 0


def test_confidence_excludes_bool_and_non_finite():
    ca = ConfidenceAgent()
    res = ca.calculate_confidence({
        "network_score": True,
        "malware_score": float("nan"),
        "phishing_score": float("inf"),
    })
    assert res["status"] == "INSUFFICIENT_EVIDENCE"
    assert res["agreement"] is None


def test_confidence_valid_zeros_are_preserved_as_available():
    ca = ConfidenceAgent()
    res = ca.calculate_confidence({"network_score": 0.0, "malware_score": 0.0, "phishing_score": 0.0})
    assert res["status"] == "COMPLETE"
    assert res["evidence_coverage"] == 1.0
    assert res["agreement"] == 1.0
    assert res["dominant_signal"] == "NONE"


def test_soc_canonical_phishing_score_contributes_weight_without_double_count():
    soc = SOCAgent()
    with (
        patch.object(soc.phishing_agent, "observe", return_value={}),
        patch.object(soc.phishing_agent, "decide", new=AsyncMock(return_value={"url_threat": 0.9, "email_threat": 0.1})),
        patch.object(soc.malware_agent, "observe", return_value={}),
        patch.object(soc.malware_agent, "decide", new=AsyncMock(return_value={"threat_score": 0.0})),
        patch.object(soc.network_agent, "observe", return_value={"features": {}}),
        patch.object(soc.network_agent, "decide", new=AsyncMock(return_value={"threat_score": 0.0, "zeroday_score": 0.0})),
    ):
        res = asyncio.run(soc.analyze_full_spectrum({"network": {}}))
        # Missing auth (0.13) & http (0.15) are excluded (Phase 7.1 BLK-7-006):
        # 0.25 * 0.90 / (1.0 - 0.13 - 0.15) = 0.225 / 0.72 = 0.3125 -> 31
        assert res["unified_risk_score"] == 31
        assert "phishing" in res["available_signals"]
        assert "auth" in res["unavailable_signals"]
        assert "http" in res["unavailable_signals"]
