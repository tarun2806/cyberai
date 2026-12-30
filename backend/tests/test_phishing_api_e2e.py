"""Phase 16 end-to-end API integration & security tests for /api/phishing/analyze and /scan."""
from contextlib import contextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.phishing import router
from app.db.session import get_db
from app.security.rbac import require_analyst, require_viewer
from app.services.email_mime_parser import MAX_RAW_EMAIL_BYTES
from tests.fixtures.synthetic_email_corpus import build_synthetic_corpus


@contextmanager
def _make_client(engine_mock, *, tenant_id="tenant-alpha"):
    app = FastAPI()
    app.dependency_overrides[require_analyst] = lambda: None
    app.dependency_overrides[require_viewer] = lambda: None
    app.dependency_overrides[get_db] = lambda: MagicMock()

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = {
            "uid": "analyst-1",
            "email": "analyst@cyberai.test",
            "role": "analyst",
            "tenant_id": tenant_id,
        }
        return await call_next(request)

    app.include_router(router, prefix="/api/phishing")

    def _mock_resolve_ingestion(request, db):
        from app.security.tenant_context import TenantAccessError, TenantContext, TenantRole
        hdr = request.headers.get("x-tenant-id")
        if hdr and hdr != tenant_id:
            raise TenantAccessError("Active membership required for requested tenant.", status_code=403)
        return TenantContext(tenant_id=tenant_id, user_id="analyst-1", role=TenantRole.ANALYST, tenant_type="organization")

    with (
        patch("app.api.phishing.get_engine", return_value=engine_mock),
        patch("app.api.phishing.resolve_ingestion_tenant", side_effect=_mock_resolve_ingestion),
    ):
        yield TestClient(app)


def _mock_engine(score=0.85, zero_vector=False):
    eng = MagicMock()
    eng.analyze_event = AsyncMock(return_value={
        "individual_scores": {} if (score is None or zero_vector) else {"phishing_email_score": score},
        "confidence": None if (score is None or zero_vector) else abs(score - 0.5) * 2,
        "explanation": {"top_features": []},
        "deep_explanation": None,
        "temporal": {"trend": "STABLE"},
        "timestamp": "2026-12-29T00:00:00Z",
        "email_zero_vector": zero_vector,
    })
    return eng


def test_analyze_empty_and_oversized_return_controlled_errors():
    with _make_client(_mock_engine()) as client:
        r_empty = client.post("/api/phishing/analyze", json={"content": "   "})
        assert r_empty.status_code == 400
        assert r_empty.json()["detail"] == "Email content cannot be empty"

        r_big = client.post("/api/phishing/analyze", json={"content": "A" * (MAX_RAW_EMAIL_BYTES + 10)})
        assert r_big.status_code == 413
        assert "exceeds maximum" in r_big.json()["detail"].lower()


def test_analyze_image_only_fixture_fails_closed_without_calling_model():
    eng = _mock_engine(score=0.01)
    fx = next(f for f in build_synthetic_corpus() if f.fixture_id == "phish_10_html_image_only_lure")
    with _make_client(eng) as client:
        resp = client.post("/api/phishing/analyze", json={"content": fx.raw_bytes.decode("utf-8")})
    assert resp.status_code == 200
    body = resp.json()
    assert body["threat_score"] is None
    assert body["verdict"] == "UNAVAILABLE"
    assert body["decision_class"] == "INSUFFICIENT_EVIDENCE"
    assert body["recommended_action"] == "NO_ACTION_INVALID_INPUT"
    assert body["automated_action_eligible"] is False
    assert eng.analyze_event.await_count == 0


def test_analyze_untrusted_auth_header_never_trusted_and_zero_vector_preserved():
    eng = _mock_engine(score=0.88)
    fx = next(f for f in build_synthetic_corpus() if f.fixture_id == "ambig_06_missing_auth_metadata")
    with _make_client(eng) as client:
        resp = client.post("/api/phishing/analyze", json={"content": fx.raw_bytes.decode("utf-8")})
    assert resp.status_code == 200
    body = resp.json()
    assert body["authentication_status"] == "UNKNOWN_NOT_PROVIDED"
    assert body["decision_class"] == "SUSPICIOUS_REVIEW"
    assert body["decision_class"] != "CONFIRMED_FINDING"
    assert body["automated_action_eligible"] is False
    assert body["mime_summary"]["html_present"] is True

    # Zero-vector fail-closed response survives API serialization
    eng_zv = _mock_engine(score=None, zero_vector=True)
    with _make_client(eng_zv) as client_zv:
        resp_zv = client_zv.post("/api/phishing/analyze", json={"content": "xyzzy obscure tokens only"})
    assert resp_zv.status_code == 200
    zv_body = resp_zv.json()
    assert zv_body["threat_score"] is None
    assert zv_body["verdict"] == "UNAVAILABLE"
    assert zv_body["email_zero_vector"] is True
    assert zv_body["decision_class"] == "INSUFFICIENT_EVIDENCE"


def test_analyze_tenant_bound_to_auth_context_and_no_payload_leak_on_error():
    eng = _mock_engine(score=0.25)
    fx = next(f for f in build_synthetic_corpus() if f.fixture_id == "legit_03_transactional_receipt")
    with _make_client(eng, tenant_id="tenant-real") as client:
        # Unauthorized spoofed X-Tenant-ID header is rejected with 403
        r_spoof = client.post(
            "/api/phishing/analyze",
            json={"content": fx.raw_bytes.decode("utf-8"), "tenant_id": "tenant-spoofed"},
            headers={"X-Tenant-ID": "tenant-spoofed"},
        )
        assert r_spoof.status_code == 403

        # Body tenant_id spoofing is ignored; verified auth tenant is bound
        resp = client.post(
            "/api/phishing/analyze",
            json={"content": fx.raw_bytes.decode("utf-8"), "tenant_id": "tenant-spoofed"},
        )
    assert resp.status_code == 200
    audit_meta = eng.analyze_event.call_args.kwargs["audit_metadata"]
    assert audit_meta["tenant_id"] == "tenant-real"
    # Raw email body never echoed in mime_summary
    assert "order #10042" not in str(resp.json()["mime_summary"]).lower()

    # Exception detail must never leak internal messages or secrets
    eng_err = _mock_engine()
    eng_err.analyze_event = AsyncMock(side_effect=RuntimeError("SECRET_INTERNAL_PATH_/etc/shadow"))
    with _make_client(eng_err) as client_err:
        r_err = client_err.post("/api/phishing/analyze", json={"content": "hello world"})
        assert r_err.status_code == 500
        assert r_err.json()["detail"] == "Analysis failed"
        assert "SECRET_INTERNAL_PATH" not in r_err.text

        r_scan_err = client_err.post("/api/phishing/scan", json={"url": "https://example.test"})
        assert r_scan_err.status_code == 500
        assert r_scan_err.json()["detail"] == "Scan failed"
        assert "SECRET_INTERNAL_PATH" not in r_scan_err.text


@pytest.mark.parametrize(
    "fixture_id",
    [
        "legit_01_html_newsletter",
        "legit_02_plain_newsletter",
        "phish_01_credential_harvest",
        "adv_03_script_style_svg_iframe",
        "adv_05_repeated_footer_boilerplate",
        "adv_10_malformed_boundary_mime",
    ],
)
def test_analyze_handles_synthetic_corpus_safely(fixture_id):
    fx = next(f for f in build_synthetic_corpus() if f.fixture_id == fixture_id)
    with _make_client(_mock_engine(score=0.60)) as client:
        resp = client.post(
            "/api/phishing/analyze",
            json={"content": fx.raw_bytes.decode("utf-8", errors="replace")},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["automated_action_eligible"] is False
    assert "<script>" not in str(body["mime_summary"]).lower()
    assert "fetch(" not in str(body["mime_summary"]).lower()


@pytest.mark.parametrize("bad_score", [float("nan"), float("inf"), float("-inf"), -0.2, 1.5, True])
def test_analyze_malformed_model_probability_fails_closed(bad_score):
    with _make_client(_mock_engine(score=bad_score)) as client:
        resp = client.post("/api/phishing/analyze", json={"content": "Normal readable email text."})
    assert resp.status_code == 200
    body = resp.json()
    assert body["threat_score"] is None
    assert body["verdict"] == "UNAVAILABLE"
    assert body["state"] == "UNAVAILABLE"
    assert body["decision_class"] == "INSUFFICIENT_EVIDENCE"
    assert body["recommended_action"] == "NO_ACTION_INVALID_INPUT"
    assert body["automated_action_eligible"] is False


def test_analyze_truncation_metadata_exposed_explicitly():
    long_text = "Quarterly business update message. " * 2000  # > 50,000 chars
    with _make_client(_mock_engine(score=0.20)) as client:
        resp = client.post("/api/phishing/analyze", json={"content": long_text})
    assert resp.status_code == 200
    body = resp.json()
    assert body["input_truncated"] is True
    assert body["mime_summary"]["input_truncated"] is True
    assert "input_truncated_at_50k" in body["missing_metadata"]


def test_analyze_claimed_failing_auth_header_not_trusted_and_analyst_verified_unspoofable():
    raw_fail_header = (
        "Authentication-Results: spf=fail dkim=fail dmarc=fail\r\n"
        "From: billing@vendor.test\r\n"
        "Reply-To: attacker@other.invalid\r\n"
        "Content-Type: text/plain\r\n\r\n"
        "Please review your invoice."
    )
    with _make_client(_mock_engine(score=0.90)) as client:
        resp = client.post(
            "/api/phishing/analyze",
            json={"content": raw_fail_header, "analyst_verified": True, "automated_action_eligible": True},
        )
    assert resp.status_code == 200
    body = resp.json()
    # Raw email auth header MUST NOT produce verified auth failures
    assert body["authentication_status"] == "UNKNOWN_NOT_PROVIDED"
    assert not any("auth_failures:" in s for s in body["corroborating_signals"])
    # Client payload MUST NOT spoof analyst_verified or automated_action_eligible
    assert body["decision_class"] != "CONFIRMED_FINDING"
    assert body["decision_class"] == "SUSPICIOUS_REVIEW"
    assert body["automated_action_eligible"] is False


@pytest.mark.parametrize(
    "score,expected_verdict,expected_decision",
    [
        (0.499, "CLEAN", "SUSPICIOUS_REVIEW"),
        (0.500, "PHISHING DETECTED", "SUSPICIOUS_REVIEW"),
        (0.950, "PHISHING DETECTED", "SUSPICIOUS_REVIEW"),  # uncorroborated high prob != CONFIRMED
        (0.050, "CLEAN", "LOW_RISK"),
    ],
)
def test_analyze_threshold_boundaries_consistent_and_never_auto_confirm(score, expected_verdict, expected_decision):
    with _make_client(_mock_engine(score=score)) as client:
        resp = client.post("/api/phishing/analyze", json={"content": "Simple benign status update."})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] == expected_verdict
    assert body["decision_class"] == expected_decision
    assert body["automated_action_eligible"] is False


def test_analyze_attachment_only_email_fails_closed_without_model_call():
    eng = _mock_engine(score=0.05)
    raw = (
        "MIME-Version: 1.0\r\n"
        'Content-Type: multipart/mixed; boundary="b1"\r\n\r\n'
        "--b1\r\n"
        'Content-Type: application/pdf; name="doc.pdf"\r\n'
        "Content-Disposition: attachment; filename=\"doc.pdf\"\r\n\r\n"
        "INERT_PDF_BYTES\r\n"
        "--b1--\r\n"
    )
    with _make_client(eng) as client:
        resp = client.post("/api/phishing/analyze", json={"content": raw})
    assert resp.status_code == 200
    body = resp.json()
    assert body["threat_score"] is None
    assert body["verdict"] == "UNAVAILABLE"
    assert body["decision_class"] == "INSUFFICIENT_EVIDENCE"
    assert body["mime_summary"]["attachment_count"] == 1
    assert eng.analyze_event.await_count == 0


def _mock_url_engine(score="MISSING", conf=0.8):
    eng = MagicMock()
    scores = {} if score == "MISSING" else {"phishing_url_score": score}
    eng.analyze_event = AsyncMock(return_value={
        "individual_scores": scores,
        "confidence": conf,
        "explanation": {"top_features": []},
        "deep_explanation": None,
        "temporal": {"trend": "STABLE"},
        "timestamp": "2026-12-29T00:00:00Z",
    })
    return eng


@pytest.mark.parametrize(
    "bad_url_score",
    ["MISSING", None, float("nan"), float("inf"), float("-inf"), -0.1, 1.1, True, False],
)
def test_scan_missing_or_invalid_url_score_returns_unavailable(bad_url_score):
    conf = float("nan") if isinstance(bad_url_score, float) else 0.5
    with _make_client(_mock_url_engine(score=bad_url_score, conf=conf)) as client:
        resp = client.post("/api/phishing/scan", json={"url": "https://example.test/page"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["threat_score"] is None
    assert body["verdict"] == "UNAVAILABLE"
    assert body["state"] == "UNAVAILABLE"
    assert body["confidence"] is None
    assert body["evidence_availability"] == "UNAVAILABLE"
    assert body["url_evidence"] == {"available": False, "status": "UNAVAILABLE", "score": None}
    assert body["decision_class"] == "INSUFFICIENT_EVIDENCE"
    assert body["recommended_action"] == "NO_ACTION_INVALID_INPUT"
    assert body["automated_action_eligible"] is False


def test_scan_genuine_zero_and_one_scores_remain_available():
    with _make_client(_mock_url_engine(score=0.0, conf=1.0)) as client:
        r0 = client.post("/api/phishing/scan", json={"url": "https://www.example.test"})
    assert r0.status_code == 200
    b0 = r0.json()
    assert b0["threat_score"] == 0
    assert b0["verdict"] == "CLEAN"
    assert b0["state"] == "MONITORING"
    assert b0["evidence_availability"] == "AVAILABLE"
    assert b0["url_evidence"] == {
        "available": True,
        "status": "AVAILABLE",
        "score": 0.0,
        "decision_threshold": 0.5,
        "model_version": None,
    }
    assert b0["automated_action_eligible"] is False

    with _make_client(_mock_url_engine(score=1.0, conf=1.0)) as client:
        r1 = client.post("/api/phishing/scan", json={"url": "https://evil.invalid/login"})
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["threat_score"] == 100
    assert b1["verdict"] == "PHISHING DETECTED"
    assert b1["state"] == "ALERT"
    assert b1["url_evidence"]["available"] is True
    assert b1["url_evidence"]["score"] == 1.0
    assert b1["automated_action_eligible"] is False


def test_scan_empty_url_rejected_and_tenant_spoofing_ignored():
    eng = _mock_url_engine(score=0.2, conf=0.6)
    with _make_client(eng, tenant_id="tenant-auth") as client:
        r_empty = client.post("/api/phishing/scan", json={"url": "   "})
        assert r_empty.status_code == 400
        assert r_empty.json()["detail"] == "URL cannot be empty"

        # Unauthorized spoofed X-Tenant-ID header is rejected with 403
        r_spoof = client.post(
            "/api/phishing/scan",
            json={"url": "https://www.example.test", "tenant_id": "tenant-spoof", "analyst_verified": True},
            headers={"X-Tenant-ID": "tenant-spoof"},
        )
        assert r_spoof.status_code == 403

        # Body tenant_id spoofing is ignored; verified auth tenant is bound
        r_ok = client.post(
            "/api/phishing/scan",
            json={"url": "https://www.example.test", "tenant_id": "tenant-spoof", "analyst_verified": True},
        )
    assert r_ok.status_code == 200
    assert eng.analyze_event.call_args.kwargs["audit_metadata"]["tenant_id"] == "tenant-auth"
    assert r_ok.json()["automated_action_eligible"] is False
