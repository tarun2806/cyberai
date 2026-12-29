"""Unit and adversarial robustness tests for the hybrid email intelligence module."""
from __future__ import annotations

from app.services.email_intelligence import (
    STRUCTURAL_FEATURE_NAMES,
    extract_structural_features,
    normalize_email_text,
)


def test_missing_auth_metadata_is_unknown_not_failure():
    exp = extract_structural_features("Please review the attached invoice.")
    assert exp.features.auth_failure_count is None
    assert exp.authentication_status == "UNKNOWN_NOT_PROVIDED"
    assert "spf_dkim_dmarc" in exp.missing_metadata
    assert "auth_failures" not in " ".join(exp.structural_indicators)


def test_sender_reply_to_and_url_domain_mismatch_detected():
    exp = extract_structural_features(
        "URGENT: click here to verify your password at http://192.168.1.5/login",
        sender="security@corp-example.com",
        reply_to="attacker@evil-domain.tk",
        display_name="billing@other-org.net",
        auth_results={"spf": "fail", "dkim": "pass", "dmarc": "fail"},
    )
    f = exp.features
    assert f.sender_reply_to_mismatch == 1
    assert f.display_name_domain_mismatch == 1
    assert f.url_sender_domain_mismatch == 1
    assert f.has_ip_url == 1
    assert f.auth_failure_count == 2
    assert exp.authentication_status == "AUTH_FAILURES_DETECTED"
    assert len(f.to_numeric_vector()) == len(STRUCTURAL_FEATURE_NAMES)


def test_benign_business_email_clean_structural_profile():
    exp = extract_structural_features(
        "Hi team, here is the agenda for Thursday's sprint planning meeting.",
        sender="alice@acme.org",
        reply_to="alice@acme.org",
        auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
    )
    assert exp.features.sender_reply_to_mismatch == 0
    assert exp.features.auth_failure_count == 0
    assert exp.features.has_ip_url == 0
    assert exp.features.urgency_indicator_count == 0
    assert exp.features.credential_request_count == 0
    assert exp.authentication_status == "AUTH_PASS_OR_NEUTRAL"


def test_adversarial_unicode_and_whitespace_normalization():
    a = normalize_email_text("ＵＲＧＥＮＴ   VERIFY\n\tPASSWORD")
    b = normalize_email_text("urgent verify password")
    assert a == b
    exp = extract_structural_features("<html><body>Ｖｅｒｉｆｙ   your  password</body></html>")
    assert exp.features.html_markup_present == 1
    assert exp.features.credential_request_count >= 1


def test_empty_and_malformed_email_inputs_safe():
    for bad in ["", "   ", None]:
        exp = extract_structural_features(bad)  # type: ignore[arg-type]
        assert exp.features.url_count == 0
        assert exp.features.auth_failure_count is None
        assert len(exp.features.to_numeric_vector()) == len(STRUCTURAL_FEATURE_NAMES)
