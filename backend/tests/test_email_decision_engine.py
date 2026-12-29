"""Tests for Phase 11 evidence-aware phishing email decision engine."""
import math
import pytest

from app.services.email_decision_engine import (
    DecisionThresholds,
    evaluate_email_decision,
)
from app.services.email_intelligence import extract_structural_features


def test_zero_vector_and_malformed_probabilities_fail_closed():
    res_zero = evaluate_email_decision(model_probability=0.92, zero_vector=True)
    assert res_zero.decision_class == "INSUFFICIENT_EVIDENCE"
    assert res_zero.recommended_action == "NO_ACTION_INVALID_INPUT"
    assert res_zero.model_probability is None
    assert res_zero.automated_action_eligible is False

    for bad in (None, float("nan"), float("inf"), float("-inf"), -0.01, 1.01, True, False, "0.8"):
        res = evaluate_email_decision(model_probability=bad)  # type: ignore[arg-type]
        assert res.decision_class == "INSUFFICIENT_EVIDENCE"
        assert res.model_probability is None
        assert res.evidence_availability == "UNAVAILABLE"


def test_missing_metadata_remains_unknown_not_failure():
    intel = extract_structural_features("Please review the attached invoice.")
    assert intel.authentication_status == "UNKNOWN_NOT_PROVIDED"
    assert intel.features.auth_failure_count is None

    res = evaluate_email_decision(model_probability=0.85, intelligence=intel)
    assert res.authentication_status == "UNKNOWN_NOT_PROVIDED"
    assert "spf_dkim_dmarc" in res.missing_metadata
    assert res.corroborating_signals == []
    # High model probability alone NEVER becomes HIGH_CONFIDENCE_PHISHING
    assert res.decision_class == "SUSPICIOUS_REVIEW"
    assert res.automated_action_eligible is False


def test_high_probability_with_corroboration_escalates_for_verification():
    intel = extract_structural_features(
        "Urgent: verify at http://192.0.2.10/login",
        sender="alerts@example.com",
        reply_to="collector@other-domain.net",
        auth_results={"spf": "fail", "dkim": "fail", "dmarc": "fail"},
    )
    res = evaluate_email_decision(
        model_probability=0.91,
        intelligence=intel,
        url_risk_score=0.82,
    )
    assert res.decision_class == "HIGH_CONFIDENCE_PHISHING"
    assert res.recommended_action == "ESCALATE_FOR_VERIFICATION"
    assert res.automated_action_eligible is False
    assert "auth_failures:3" in res.corroborating_signals
    assert "sender_reply_to_domain_mismatch" in res.corroborating_signals
    assert "ip_literal_url" in res.corroborating_signals
    assert "high_url_risk_score" in res.corroborating_signals


def test_contradictory_auth_pass_holds_high_prob_at_suspicious_review():
    intel = extract_structural_features(
        "Your quarterly statement is ready. Click here to view billing details.",
        sender="billing@trusted-corp.example",
        reply_to="billing@trusted-corp.example",
        display_name="Trusted Corp <billing@trusted-corp.example>",
        auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
    )
    res = evaluate_email_decision(model_probability=0.88, intelligence=intel)
    assert res.decision_class == "SUSPICIOUS_REVIEW"
    assert res.recommended_action == "ANALYST_REVIEW"
    assert "auth_pass_no_identity_mismatch" in res.contradictory_evidence
    assert res.automated_action_eligible is False


def test_weak_heuristics_never_override_low_model_probability():
    intel = extract_structural_features(
        "Urgent payment invoice reminder — click here to confirm password reset.",
        sender="ops@company.example",
        reply_to="ops@company.example",
        auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
    )
    res = evaluate_email_decision(model_probability=0.08, intelligence=intel)
    assert res.decision_class == "LOW_RISK"
    assert res.recommended_action == "MONITOR"
    assert len(res.weak_heuristic_signals) >= 2
    assert res.corroborating_signals == []


def test_low_prob_with_strong_url_risk_triggers_review():
    res = evaluate_email_decision(model_probability=0.10, url_risk_score=0.90)
    assert res.decision_class == "SUSPICIOUS_REVIEW"
    assert "high_url_risk_score" in res.corroborating_signals


def test_confirmed_finding_requires_explicit_analyst_verification():
    res = evaluate_email_decision(model_probability=0.95, analyst_verified=False)
    assert res.decision_class != "CONFIRMED_FINDING"

    res_verified = evaluate_email_decision(model_probability=0.95, analyst_verified=True)
    assert res_verified.decision_class == "CONFIRMED_FINDING"
    assert res_verified.recommended_action == "QUARANTINE_APPROVED"
    assert res_verified.automated_action_eligible is False


def test_no_raw_email_or_pii_leaks_in_decision_result():
    secret_body = "TOP_SECRET_CREDENTIAL_XYZ123 https://evil.example/reset"
    intel = extract_structural_features(secret_body, sender="victim@company.example")
    res = evaluate_email_decision(model_probability=0.60, intelligence=intel)
    rendered = repr(res)
    assert "TOP_SECRET_CREDENTIAL_XYZ123" not in rendered
    assert "victim@company.example" not in rendered
    assert math.isfinite(res.model_probability or 0.0)


def test_custom_thresholds_respected():
    thr = DecisionThresholds(low_risk_ceiling=0.20, review_threshold=0.50, high_confidence_threshold=0.80)
    res = evaluate_email_decision(model_probability=0.19, thresholds=thr)
    assert res.decision_class == "LOW_RISK"
