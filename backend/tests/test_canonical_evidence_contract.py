"""Phase 4.2 — CanonicalEvidence schema, adapter, serialization & SOC tests."""
import asyncio
import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from uuid import UUID

import pytest
from pydantic import ValidationError

from backend.app.agents.soc_agent import SOCAgent
from backend.app.core.canonical_evidence import (
    CanonicalEvidence,
    adapt_malware_evidence,
    adapt_network_evidence,
    adapt_phishing_evidence,
    normalize_unit_score,
)


def test_normalize_unit_score_edge_cases():
    assert normalize_unit_score(None) is None
    assert normalize_unit_score(0) == 0.0
    assert normalize_unit_score(1.0) == 1.0
    for bad in (True, False, "0.5", float("nan"), float("inf"), -0.1, 1.1):
        with pytest.raises(ValueError):
            normalize_unit_score(bad)


def test_schema_rejects_naive_timestamp_and_extra_fields():
    with pytest.raises(ValidationError):
        CanonicalEvidence(
            source_module="network",
            analysis_status="COMPLETE",
            observed_at=datetime(2026, 1, 1, 12, 0, 0),  # naive
        )
    with pytest.raises(ValidationError):
        CanonicalEvidence(
            source_module="network",
            analysis_status="COMPLETE",
            unknown_field="nope",
        )


def test_schema_json_roundtrip_preserves_types_and_zero_score():
    ev = CanonicalEvidence(
        source_module="malware",
        analysis_status="COMPLETE",
        risk_score=0.0,
        confidence=0.9,
        verdict="benign",
        observed_at=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
    )
    payload = ev.model_dump(mode="json")
    raw = json.dumps(payload)
    reloaded = CanonicalEvidence.model_validate_json(raw)
    assert isinstance(reloaded.evidence_id, UUID)
    assert reloaded.risk_score == 0.0
    assert reloaded.tenant_id is None
    assert reloaded.observed_at.tzinfo is not None


def test_adapters_preserve_invalid_and_partial_states():
    ne = adapt_network_evidence({"status": "invalid_input", "threat_score": None, "validation_errors": {"missing_features": ["destination_port"]}})
    assert ne.analysis_status == "INVALID_INPUT"
    assert ne.risk_score is None
    assert ne.verdict is None
    assert "validation_errors" in ne.indicators

    me = adapt_malware_evidence({"status": "DEGRADED", "explanation_reason": "MALWARE_MODEL_UNAVAILABLE"})
    assert me.analysis_status == "DEGRADED"
    assert me.risk_score is None

    pe = adapt_phishing_evidence({"status": "invalid_input", "url_threat": None, "email_threat": None})
    assert pe.analysis_status == "INVALID_INPUT"
    assert pe.risk_score is None
    assert pe.indicators["url_threat"] is None

    pe_url = adapt_phishing_evidence({"status": "CLEAN", "url_threat": 0.15, "email_threat": None, "confidence": 0.7})
    assert pe_url.analysis_status == "COMPLETE"
    assert pe_url.risk_score == 0.15
    assert pe_url.indicators["email_threat"] is None


def test_soc_emits_canonical_evidence_list():
    soc = SOCAgent()
    with (
        patch.object(soc.phishing_agent, "observe", return_value={}),
        patch.object(soc.phishing_agent, "decide", new=AsyncMock(return_value={"status": "CLEAN", "url_threat": 0.1, "email_threat": None, "confidence": 0.8})),
        patch.object(soc.malware_agent, "observe", return_value={}),
        patch.object(soc.malware_agent, "decide", new=AsyncMock(return_value={"status": "CLEAN", "threat_score": 0.0, "confidence": 1.0, "process_id": 12})),
        patch.object(soc.network_agent, "observe", return_value={"features": {}}),
        patch.object(soc.network_agent, "decide", new=AsyncMock(return_value={"status": "invalid_input", "threat_score": None, "zeroday_score": None})),
    ):
        res = asyncio.run(soc.analyze_full_spectrum({"network": {}}))
        evs = res["canonical_evidence"]
        assert len(evs) == 5
        by_mod = {e["source_module"]: e for e in evs}
        assert by_mod["network"]["analysis_status"] == "INVALID_INPUT"
        assert by_mod["network"]["risk_score"] is None
        assert by_mod["malware"]["risk_score"] == 0.0
        assert by_mod["phishing"]["risk_score"] == 0.1
        assert by_mod["auth"]["analysis_status"] == "INSUFFICIENT_EVIDENCE"
        assert by_mod["http"]["analysis_status"] == "INSUFFICIENT_EVIDENCE"
        assert len({e["evidence_id"] for e in evs}) == 5
