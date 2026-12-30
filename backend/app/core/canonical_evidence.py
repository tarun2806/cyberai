"""Canonical, versioned evidence envelope and module adapters (Phase 4.2).

Standardizes outputs from NetworkAgent, MalwareAgent, and PhishingAgent into
a single strongly-typed Pydantic v2 record without losing module-specific
indicators or conflating unavailable/invalid states with benign (0.0) scores.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

EVIDENCE_SCHEMA_VERSION = "1.0"

SourceModule = Literal["phishing", "malware", "network", "auth", "http", "threat_intelligence", "analyst"]
AnalysisStatus = Literal[
    "COMPLETE",
    "PARTIAL_ANALYSIS",
    "INSUFFICIENT_EVIDENCE",
    "INVALID_INPUT",
    "DEGRADED",
    "UNSUPPORTED",
    "FAIL_SUSPICIOUS",
]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_unit_score(value: Any) -> Optional[float]:
    """Validate normalized [0.0, 1.0] score; preserve None and valid 0.0."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid score")
    if not isinstance(value, (int, float)):
        raise ValueError(f"Score must be numeric, got {type(value).__name__}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError("Score must be finite")
    if not 0.0 <= fval <= 1.0:
        raise ValueError(f"Score must be within [0.0, 1.0], got {fval}")
    return fval


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware")
    return dt


class CanonicalEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = EVIDENCE_SCHEMA_VERSION
    evidence_id: UUID = Field(default_factory=uuid4)
    # Intentionally Optional[str] = None until Phase 4.3 tenant migration lands.
    # Never default to a synthetic/shared tenant identifier.
    tenant_id: Optional[str] = None

    source_module: SourceModule
    source_type: str = "model_prediction"

    observed_at: datetime = Field(default_factory=_utc_now)
    ingested_at: datetime = Field(default_factory=_utc_now)

    entity_type: Optional[str] = None
    entity_reference: Optional[str] = None

    verdict: Optional[str] = None
    severity: Optional[str] = None

    confidence: Optional[float] = None
    risk_score: Optional[float] = None

    analysis_status: AnalysisStatus

    model_name: Optional[str] = None
    model_version: Optional[str] = None
    feature_contract_version: Optional[str] = None

    indicators: Dict[str, Any] = Field(default_factory=dict)
    explanation: Optional[str] = None
    provenance: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("observed_at", "ingested_at")
    @classmethod
    def _validate_tz_aware(cls, v: datetime) -> datetime:
        return _ensure_aware(v)

    @field_validator("confidence", "risk_score", mode="before")
    @classmethod
    def _validate_score(cls, v: Any) -> Optional[float]:
        return normalize_unit_score(v)


def _score_to_severity(score: Optional[float]) -> Optional[str]:
    if score is None:
        return "INSUFFICIENT_EVIDENCE"
    if score >= 0.85:
        return "CRITICAL"
    if score >= 0.65:
        return "HIGH"
    if score >= 0.40:
        return "MEDIUM"
    if score >= 0.15:
        return "LOW"
    return "INFORMATIONAL"


def _normalize_agent_status(raw_status: Optional[str], has_score: bool) -> AnalysisStatus:
    s = (raw_status or "").upper()
    if s == "INVALID_INPUT":
        return "INVALID_INPUT"
    if s == "DEGRADED":
        return "DEGRADED"
    if s == "FAIL_SUSPICIOUS":
        return "FAIL_SUSPICIOUS"
    if s == "PARTIAL_ANALYSIS":
        return "PARTIAL_ANALYSIS"
    if s == "UNSUPPORTED":
        return "UNSUPPORTED"
    if not has_score:
        return "INSUFFICIENT_EVIDENCE"
    return "COMPLETE"


def adapt_network_evidence(
    result: Dict[str, Any],
    *,
    observed_at: Optional[datetime] = None,
    provenance: Optional[Dict[str, Any]] = None,
) -> CanonicalEvidence:
    if not isinstance(result, dict):
        raise ValueError("NetworkAgent result must be a dict")
    raw_score = result.get("threat_score")
    raw_conf = result.get("confidence")
    raw_status = result.get("status")
    status = _normalize_agent_status(raw_status, raw_score is not None)
    verdict = (
        None if status in ("INVALID_INPUT", "DEGRADED", "INSUFFICIENT_EVIDENCE")
        else ("malicious" if (raw_score is not None and raw_score >= 0.5) else "benign")
    )
    indicators: Dict[str, Any] = {}
    if result.get("zeroday_score") is not None:
        indicators["zeroday_score"] = result.get("zeroday_score")
    if result.get("port_scan") is not None:
        indicators["port_scan"] = result.get("port_scan")
    if result.get("validation_errors") is not None:
        indicators["validation_errors"] = result.get("validation_errors")

    return CanonicalEvidence(
        source_module="network",
        observed_at=_ensure_aware(observed_at) if observed_at else _utc_now(),
        entity_type="ip" if result.get("source_ip") else None,
        entity_reference=result.get("source_ip"),
        verdict=verdict,
        severity=_score_to_severity(normalize_unit_score(raw_score)) if status == "COMPLETE" else status,
        confidence=raw_conf if status == "COMPLETE" else None,
        risk_score=raw_score if status not in ("INVALID_INPUT", "DEGRADED") else None,
        analysis_status=status,
        model_version=result.get("model_version"),
        feature_contract_version=result.get("feature_contract_version"),
        indicators=indicators,
        explanation=result.get("explanation_reason"),
        provenance=provenance or {"adapter": "adapt_network_evidence"},
    )


def adapt_malware_evidence(
    result: Dict[str, Any],
    *,
    observed_at: Optional[datetime] = None,
    provenance: Optional[Dict[str, Any]] = None,
) -> CanonicalEvidence:
    if not isinstance(result, dict):
        raise ValueError("MalwareAgent result must be a dict")
    raw_score = result.get("threat_score")
    raw_conf = result.get("confidence")
    raw_status = result.get("status")
    status = _normalize_agent_status(raw_status, raw_score is not None)
    verdict = (
        None if status in ("INVALID_INPUT", "DEGRADED", "INSUFFICIENT_EVIDENCE")
        else ("malicious" if raw_status == "MALICIOUS" or (raw_score is not None and raw_score >= 0.5) else "benign")
    )
    indicators: Dict[str, Any] = {"process_id": result.get("process_id")}
    if result.get("validation_errors") is not None:
        indicators["validation_errors"] = result.get("validation_errors")

    return CanonicalEvidence(
        source_module="malware",
        observed_at=_ensure_aware(observed_at) if observed_at else _utc_now(),
        entity_type="process" if result.get("process_id") is not None else None,
        entity_reference=str(result.get("process_id")) if result.get("process_id") is not None else None,
        verdict=verdict,
        severity=_score_to_severity(normalize_unit_score(raw_score)) if status == "COMPLETE" else status,
        confidence=raw_conf if status == "COMPLETE" else None,
        risk_score=raw_score if status not in ("INVALID_INPUT", "DEGRADED") else None,
        analysis_status=status,
        model_name="malware_lightgbm_2026_08" if status == "COMPLETE" else None,
        indicators=indicators,
        explanation=result.get("explanation_reason"),
        provenance=provenance or {"adapter": "adapt_malware_evidence"},
    )


def adapt_phishing_evidence(
    result: Dict[str, Any],
    *,
    observed_at: Optional[datetime] = None,
    provenance: Optional[Dict[str, Any]] = None,
) -> CanonicalEvidence:
    if not isinstance(result, dict):
        raise ValueError("PhishingAgent result must be a dict")
    url_t = normalize_unit_score(result.get("url_threat"))
    email_t = normalize_unit_score(result.get("email_threat"))
    valid_parts = [v for v in (url_t, email_t) if v is not None]
    agg_score = max(valid_parts) if valid_parts else None
    raw_status = result.get("status")
    status = _normalize_agent_status(raw_status, agg_score is not None)
    verdict = (
        None if status in ("INVALID_INPUT", "DEGRADED", "INSUFFICIENT_EVIDENCE", "FAIL_SUSPICIOUS")
        else ("malicious" if (agg_score is not None and agg_score >= 0.5) else "benign")
    )
    indicators: Dict[str, Any] = {
        "url_threat": url_t,
        "email_threat": email_t,
    }
    return CanonicalEvidence(
        source_module="phishing",
        observed_at=_ensure_aware(observed_at) if observed_at else _utc_now(),
        verdict=verdict,
        severity=_score_to_severity(agg_score) if status in ("COMPLETE", "PARTIAL_ANALYSIS") else status,
        confidence=result.get("confidence") if status in ("COMPLETE", "PARTIAL_ANALYSIS") else None,
        risk_score=agg_score if status not in ("INVALID_INPUT", "DEGRADED", "FAIL_SUSPICIOUS") else None,
        analysis_status=status,
        model_version=result.get("version"),
        indicators=indicators,
        explanation=result.get("explanation_reason"),
        provenance=provenance or {"adapter": "adapt_phishing_evidence"},
    )


def adapt_auth_evidence(
    result: Dict[str, Any],
    *,
    observed_at: Optional[datetime] = None,
    provenance: Optional[Dict[str, Any]] = None,
) -> CanonicalEvidence:
    """Adapt AuthAgent output into a CanonicalEvidence envelope (no fabricated fields)."""
    if not isinstance(result, dict):
        raise ValueError("AuthAgent result must be a dict")
    raw_score = normalize_unit_score(result.get("threat_score"))
    raw_status = result.get("status")
    status = _normalize_agent_status(raw_status, raw_score is not None)
    verdict = (
        None if status in ("INVALID_INPUT", "DEGRADED", "INSUFFICIENT_EVIDENCE")
        else ("malicious" if (raw_score is not None and raw_score >= 0.5) else "benign")
    )
    indicators: Dict[str, Any] = {}
    for key in ("reason", "attack_type", "failed_attempts", "username", "source_ip"):
        if result.get(key) is not None:
            indicators[key] = result.get(key)
    return CanonicalEvidence(
        source_module="auth",
        source_type="rule_detection",
        observed_at=_ensure_aware(observed_at) if observed_at else _utc_now(),
        entity_type="user" if result.get("username") else ("ip" if result.get("source_ip") else None),
        entity_reference=result.get("username") or result.get("source_ip"),
        verdict=verdict,
        severity=_score_to_severity(raw_score) if status == "COMPLETE" else status,
        confidence=normalize_unit_score(result.get("confidence")) if status == "COMPLETE" else None,
        risk_score=raw_score if status not in ("INVALID_INPUT", "DEGRADED") else None,
        analysis_status=status,
        indicators=indicators,
        explanation=result.get("reason") or result.get("explanation_reason"),
        provenance=provenance or {"adapter": "adapt_auth_evidence"},
    )


def adapt_http_evidence(
    result: Dict[str, Any],
    *,
    observed_at: Optional[datetime] = None,
    provenance: Optional[Dict[str, Any]] = None,
) -> CanonicalEvidence:
    """Adapt HTTPDetector output into a CanonicalEvidence envelope (no fabricated fields)."""
    if not isinstance(result, dict):
        raise ValueError("HTTPDetector result must be a dict")
    raw_score = normalize_unit_score(result.get("threat_score"))
    raw_status = result.get("status")
    status = _normalize_agent_status(raw_status, raw_score is not None)
    verdict = (
        None if status in ("INVALID_INPUT", "DEGRADED", "INSUFFICIENT_EVIDENCE")
        else ("malicious" if (raw_score is not None and raw_score >= 0.5) else "benign")
    )
    indicators: Dict[str, Any] = {}
    for key in ("matches", "attack_types", "reason", "path", "method"):
        if result.get(key) is not None:
            indicators[key] = result.get(key)
    return CanonicalEvidence(
        source_module="http",
        source_type="rule_detection",
        observed_at=_ensure_aware(observed_at) if observed_at else _utc_now(),
        entity_type="url" if result.get("path") else None,
        entity_reference=result.get("path"),
        verdict=verdict,
        severity=_score_to_severity(raw_score) if status == "COMPLETE" else status,
        confidence=normalize_unit_score(result.get("confidence")) if status == "COMPLETE" else None,
        risk_score=raw_score if status not in ("INVALID_INPUT", "DEGRADED") else None,
        analysis_status=status,
        indicators=indicators,
        explanation=result.get("reason") or result.get("explanation_reason"),
        provenance=provenance or {"adapter": "adapt_http_evidence"},
    )
