"""Comprehensive tests for EmailShadowScoringService security, privacy, isolation, and concurrency."""
from __future__ import annotations

import ast
import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.config.settings import Settings
from app.services.email_shadow_service import (
    APPROVED_CANDIDATE_ROOT,
    DEFAULT_MODEL_NAME,
    DEFAULT_VECTORIZER_NAME,
    EmailShadowScoringService,
)


def test_shadow_scoring_disabled_by_default():
    s = Settings()
    assert s.EMAIL_SHADOW_SCORING_ENABLED is False
    svc = EmailShadowScoringService(enabled=False)
    try:
        res = svc.score(email_text="hello world", tenant_id="tenant-a")
        assert res.status == "disabled"
        assert res.probability is None
        assert res.predicted_label is None
        assert svc.get_tenant_observations("tenant-a") == []
    finally:
        svc.shutdown()


def test_valid_candidate_inference_and_version_tracking():
    svc = EmailShadowScoringService(enabled=True, model_version="tfidf_logreg_w12_meajor_v1")
    try:
        res = svc.score(
            email_text="URGENT: verify your account password now at http://phish.example/login",
            tenant_id="tenant-a",
            production_score=0.2,
            production_label=0,
            event_ref="evt-001",
        )
        assert res.status == "ok"
        assert res.model_version == "tfidf_logreg_w12_meajor_v1"
        assert res.probability is not None and 0.0 <= res.probability <= 1.0
        assert res.predicted_label in (0, 1)
        assert res.latency_ms is not None and res.latency_ms >= 0.0
    finally:
        svc.shutdown()


def test_untrusted_artifact_path_rejected(tmp_path: Path):
    svc = EmailShadowScoringService(
        enabled=True,
        model_path=tmp_path / "evil.pkl",
        vectorizer_path=tmp_path / "evil_vec.pkl",
    )
    try:
        res = svc.score(email_text="hello", tenant_id="tenant-a")
        assert res.status == "unavailable"
        assert res.error_code == "UNTRUSTED_ARTIFACT_PATH"
    finally:
        svc.shutdown()


def test_symlink_artifact_escape_rejected(tmp_path: Path):
    link = tmp_path / "model_link.pkl"
    link.symlink_to(APPROVED_CANDIDATE_ROOT / DEFAULT_MODEL_NAME)
    svc = EmailShadowScoringService(enabled=True, model_path=link)
    try:
        res = svc.score(email_text="hello", tenant_id="tenant-a")
        assert res.status == "unavailable"
        assert res.error_code == "UNTRUSTED_ARTIFACT_PATH"
    finally:
        svc.shutdown()


def test_missing_candidate_artifact_returns_unavailable():
    svc = EmailShadowScoringService(
        enabled=True,
        model_path=APPROVED_CANDIDATE_ROOT / "does_not_exist.pkl",
    )
    try:
        res = svc.score(email_text="hello", tenant_id="tenant-a")
        assert res.status == "unavailable"
        assert res.error_code == "MISSING_CANDIDATE_ARTIFACT"
    finally:
        svc.shutdown()


def test_invalid_artifact_checksum_rejected(tmp_path: Path):
    bad_manifest = tmp_path / "bad_manifest.json"
    bad_manifest.write_text(
        json.dumps(
            {
                "artifacts": [
                    {"name": DEFAULT_VECTORIZER_NAME, "sha256": "0" * 64},
                    {"name": DEFAULT_MODEL_NAME, "sha256": "1" * 64},
                ]
            }
        )
    )
    svc = EmailShadowScoringService(enabled=True, manifest_path=bad_manifest)
    try:
        res = svc.score(email_text="hello world", tenant_id="tenant-a")
        assert res.status == "unavailable"
        assert res.error_code == "VECTORIZER_CHECKSUM_MISMATCH"
    finally:
        svc.shutdown()


def test_malformed_manifest_rejected(tmp_path: Path):
    bad_manifest = tmp_path / "corrupt.json"
    bad_manifest.write_text("{not-valid-json")
    svc = EmailShadowScoringService(enabled=True, manifest_path=bad_manifest)
    try:
        res = svc.score(email_text="hello world", tenant_id="tenant-a")
        assert res.status == "unavailable"
        assert res.error_code == "MANIFEST_MALFORMED"
    finally:
        svc.shutdown()


def test_hmac_event_ref_tenant_separated_and_fail_closed():
    svc_no_secret = EmailShadowScoringService(enabled=True, hmac_secret="")
    try:
        res = svc_no_secret.score(email_text="hello", tenant_id="tenant-a", event_ref="same-id")
        assert res.status == "unavailable"
        assert res.error_code == "MISSING_HMAC_SECRET"
    finally:
        svc_no_secret.shutdown()

    svc = EmailShadowScoringService(enabled=True, hmac_secret="test-secret-key-xyz")
    try:
        svc.score(email_text="hello", tenant_id="tenant-a", event_ref="same-id")
        svc.score(email_text="hello", tenant_id="tenant-b", event_ref="same-id")
        ref_a = svc.get_tenant_observations("tenant-a")[0].event_ref
        ref_b = svc.get_tenant_observations("tenant-b")[0].event_ref
        assert ref_a != ref_b
        assert len(ref_a) == 16 and len(ref_b) == 16
    finally:
        svc.shutdown()


def test_malformed_email_input_handled_safely():
    svc = EmailShadowScoringService(enabled=True)
    try:
        for bad in [None, "", "   ", 12345, {"body": "x"}]:
            res = svc.score(email_text=bad, tenant_id="tenant-a")
            assert res.status == "invalid_input"
            assert res.error_code == "INVALID_EMAIL_TEXT"
            assert res.probability is None
    finally:
        svc.shutdown()


def test_missing_tenant_id_rejected():
    svc = EmailShadowScoringService(enabled=True)
    try:
        res = svc.score(email_text="hello", tenant_id="")
        assert res.status == "error"
        assert res.error_code == "MISSING_TENANT_ID"
    finally:
        svc.shutdown()


def test_inference_exception_isolated():
    svc = EmailShadowScoringService(enabled=True)
    try:
        assert svc._ensure_loaded() is None

        class BoomModel:
            def predict_proba(self, _X):
                raise RuntimeError("boom secret-body-should-not-leak")

        svc._model = BoomModel()
        res = svc.score(email_text="sensitive-email-content-xyz@example.com", tenant_id="tenant-a")
        assert res.status == "error"
        assert res.error_code == "INFERENCE_EXCEPTION"
        assert res.probability is None
    finally:
        svc.shutdown()


def test_hanging_inference_times_out_and_queue_saturates():
    release = threading.Event()
    svc = EmailShadowScoringService(enabled=True, max_workers=1, max_inflight=1, timeout_ms=50.0)
    try:
        assert svc._ensure_loaded() is None

        class SlowModel:
            def predict_proba(self, _X):
                release.wait(timeout=2.0)
                return [[0.8, 0.2]]

        svc._model = SlowModel()
        t0 = time.perf_counter()
        res1 = svc.score(email_text="first slow email", tenant_id="tenant-s")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert res1.status == "timeout"
        assert res1.error_code == "INFERENCE_TIMEOUT_EXCEEDED"
        assert elapsed_ms < 500.0

        # Second call while worker slot is occupied must fail fast with QUEUE_FULL
        res2 = svc.submit_shadow(email_text="second email", tenant_id="tenant-s")
        assert res2.status == "queue_full"
        assert res2.error_code == "QUEUE_FULL"
        assert svc.get_tenant_metrics("tenant-s")["queue_dropped"] >= 1
    finally:
        release.set()
        svc.shutdown(wait=False)


def test_tenant_isolation_cross_tenant_review_denied_and_no_pii_logged(caplog):
    secret = "CONFIDENTIAL_PAYROLL_TOKEN_991188 user@private-corp.example"
    svc = EmailShadowScoringService(enabled=True)
    try:
        with caplog.at_level(logging.DEBUG):
            res_a = svc.score(
                email_text=secret,
                tenant_id="tenant-alpha",
                production_score=0.1,
                production_label=0,
                event_ref="ref-a",
            )
            svc.score(
                email_text="team sync tomorrow",
                tenant_id="tenant-beta",
                production_score=0.05,
                production_label=0,
                event_ref="ref-b",
            )
        assert res_a.status == "ok"
        assert secret not in caplog.text
        assert "user@private-corp.example" not in caplog.text

        obs_a = svc.get_tenant_observations("tenant-alpha")
        obs_b = svc.get_tenant_observations("tenant-beta")
        assert len(obs_a) == 1 and len(obs_b) == 1
        assert secret not in json.dumps(obs_a[0].__dict__)

        # Cross-tenant human review MUST be rejected
        assert svc.record_human_review(tenant_id="tenant-beta", event_ref=obs_a[0].event_ref, verified_label=1) is False
        assert svc.get_tenant_observations("tenant-alpha")[0].verified_label is None
        # Same-tenant human review succeeds
        assert svc.record_human_review(tenant_id="tenant-alpha", event_ref=obs_a[0].event_ref, verified_label=1) is True
        assert svc.get_tenant_observations("tenant-alpha")[0].verified_label == 1
    finally:
        svc.shutdown()


def test_metrics_do_not_fabricate_accuracy_without_verified_labels():
    svc = EmailShadowScoringService(enabled=True)
    try:
        svc.score(
            email_text="verify your bank account now",
            tenant_id="tenant-m",
            production_score=0.4,
            production_label=0,
            event_ref="m-1",
        )
        metrics = svc.get_tenant_metrics("tenant-m")
        assert metrics["total_observations"] == 1
        assert metrics["verified_human_reviews"] == 0
        assert metrics["verified_outcomes"] is None
        assert "precision" not in metrics
        assert "recall" not in metrics
        assert "accuracy" not in metrics
    finally:
        svc.shutdown()


def test_shutdown_rejects_new_submissions():
    svc = EmailShadowScoringService(enabled=True)
    svc.shutdown()
    res = svc.submit_shadow(email_text="after shutdown", tenant_id="tenant-a")
    assert res.status == "unavailable"
    assert res.error_code == "SERVICE_CLOSED"


def test_shadow_service_does_not_trigger_soar_or_change_production():
    """Confirm the shadow service module has no SOAR/blocking/production-model imports."""
    src = Path(__file__).resolve().parents[1] / "app" / "services" / "email_shadow_service.py"
    code = src.read_text()
    tree = ast.parse(code)
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name.lower() for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module.lower())
    assert not any("soar" in m or "quarantine" in m or "inference_engine" in m or "phishing_agent" in m for m in imports)
    assert "phishing_email_logistic_v2" not in code
    assert "block_ip" not in code
    # API hook must not trust raw X-Tenant-ID header
    api_src = (Path(__file__).resolve().parents[1] / "app" / "api" / "phishing.py").read_text()
    assert 'request.headers.get("X-Tenant-ID")' not in api_src


# --- Merged from test_email_shadow_lifecycle.py ---
import threading
import time



def test_repeated_startup_shutdown_cycles():
    for _ in range(5):
        svc = EmailShadowScoringService(enabled=True, max_workers=2, max_inflight=4)
        res = svc.score(email_text="urgent account check", tenant_id="t-cycle")
        assert res.status == "ok"
        svc.shutdown(wait=True)
        after = svc.submit_shadow(email_text="post stop", tenant_id="t-cycle")
        assert after.status == "unavailable"
        assert after.error_code == "SERVICE_CLOSED"


def test_worker_exceptions_release_permits_and_never_exhaust_capacity():
    svc = EmailShadowScoringService(enabled=True, max_workers=1, max_inflight=1, timeout_ms=500.0)
    try:
        assert svc._ensure_loaded() is None
        orig_model = svc._model

        class FailingModel:
            def predict_proba(self, _X):
                raise RuntimeError("boom")

        svc._model = FailingModel()
        for i in range(5):
            r = svc.score(email_text="trigger failure", tenant_id="t-err", event_ref=f"e{i}")
            assert r.status == "error"
            assert r.error_code == "INFERENCE_EXCEPTION"

        # Permit MUST still be available for healthy inference
        svc._model = orig_model
        ok = svc.score(email_text="healthy message", tenant_id="t-err", event_ref="ok")
        assert ok.status == "ok"
    finally:
        svc.shutdown(wait=True)


def test_recovery_after_timed_out_worker_completes():
    release = threading.Event()
    svc = EmailShadowScoringService(enabled=True, max_workers=1, max_inflight=1, timeout_ms=40.0)
    try:
        assert svc._ensure_loaded() is None
        orig_model = svc._model

        class SlowOnce:
            def predict_proba(self, _X):
                release.wait(timeout=1.0)
                return [[0.6, 0.4]]

        svc._model = SlowOnce()
        r1 = svc.score(email_text="slow email", tenant_id="t-rec", event_ref="r1")
        assert r1.status == "timeout"

        r_sat = svc.submit_shadow(email_text="while stuck", tenant_id="t-rec", event_ref="r2")
        assert r_sat.status == "queue_full"

        release.set()
        time.sleep(0.15)
        svc._model = orig_model
        svc.timeout_ms = 500.0
        r3 = svc.score(email_text="recovered email", tenant_id="t-rec", event_ref="r3")
        assert r3.status == "ok"
    finally:
        release.set()
        svc.shutdown(wait=True)


def test_outstanding_tasks_handled_cleanly_on_shutdown():
    release = threading.Event()
    svc = EmailShadowScoringService(enabled=True, max_workers=1, max_inflight=2, timeout_ms=500.0)
    assert svc._ensure_loaded() is None

    class SlowModel:
        def predict_proba(self, _X):
            release.wait(timeout=0.5)
            return [[0.9, 0.1]]

    svc._model = SlowModel()
    assert svc.submit_shadow(email_text="in flight 1", tenant_id="t-sd").status == "queued"
    assert svc.submit_shadow(email_text="in flight 2", tenant_id="t-sd").status == "queued"
    svc.shutdown(wait=False)
    release.set()
    assert svc.submit_shadow(email_text="after shutdown", tenant_id="t-sd").error_code == "SERVICE_CLOSED"
