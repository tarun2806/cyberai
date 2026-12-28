"""Reproducible, non-interfering benchmark for EmailShadowScoringService.

Measures separately (zero cross-contamination between burst and latency tests):
1. Cold model loading (SHA-256 verification + joblib.load).
2. Warm model inference (TF-IDF transform + LogisticRegression.predict_proba).
3. End-to-end score() completion (asserts status == 'ok').
4. Queue submission overhead (disabled vs enabled non-blocking submit_shadow).
5. Queue saturation behavior (burst > max_inflight).
6. Recovery after a deliberately slow/timed-out task finishes.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.services.email_shadow_service import EmailShadowScoringService  # noqa: E402


def stats(values: List[float]) -> Dict[str, float | int]:
    arr = np.asarray(values, dtype=float)
    return {
        "n": int(len(arr)),
        "p50_ms": round(float(np.percentile(arr, 50)), 4),
        "p95_ms": round(float(np.percentile(arr, 95)), 4),
        "max_ms": round(float(np.max(arr)), 4),
    }


def main() -> None:
    sample = (
        "urgent security notice verify your corporate account password immediately "
        "using the portal link http://example-verify.invalid/login"
    )
    warmup_n = 10
    sample_n = 100

    # 1. Cold model load
    svc_cold = EmailShadowScoringService(enabled=True, max_workers=2, max_inflight=8)
    t0 = time.perf_counter()
    load_err = svc_cold._ensure_loaded()
    cold_load_ms = (time.perf_counter() - t0) * 1000.0
    assert load_err is None, f"Load failed: {load_err}"

    # 2. Warm direct TF-IDF + LogisticRegression inference (no executor overhead)
    norm = sample.strip().lower()
    for _ in range(warmup_n):
        _ = svc_cold._model.predict_proba(svc_cold._vectorizer.transform([norm]))
    tfidf_ms: List[float] = []
    clf_ms: List[float] = []
    total_inf_ms: List[float] = []
    for _ in range(sample_n):
        t0 = time.perf_counter()
        X = svc_cold._vectorizer.transform([norm])
        t1 = time.perf_counter()
        _ = svc_cold._model.predict_proba(X)
        t2 = time.perf_counter()
        tfidf_ms.append((t1 - t0) * 1000.0)
        clf_ms.append((t2 - t1) * 1000.0)
        total_inf_ms.append((t2 - t0) * 1000.0)

    # 3. End-to-end score() completion (strictly asserts status == 'ok')
    for i in range(warmup_n):
        r = svc_cold.score(email_text=sample, tenant_id="e2e-warm", event_ref=f"w{i}")
        assert r.status == "ok", r
    e2e_ms: List[float] = []
    ok_count = 0
    for i in range(sample_n):
        t0 = time.perf_counter()
        r = svc_cold.score(email_text=sample, tenant_id="e2e-ok", event_ref=f"ok{i}")
        e2e_ms.append((time.perf_counter() - t0) * 1000.0)
        assert r.status == "ok", f"Unexpected non-ok status in e2e benchmark: {r}"
        ok_count += 1
    e2e_metrics = svc_cold.get_tenant_metrics("e2e-ok")
    svc_cold.shutdown(wait=True)

    # 4. Disabled submit_shadow() overhead
    svc_off = EmailShadowScoringService(enabled=False)
    off_ms: List[float] = []
    for i in range(sample_n):
        t0 = time.perf_counter()
        r = svc_off.submit_shadow(email_text=sample, tenant_id="off", event_ref=f"o{i}")
        off_ms.append((time.perf_counter() - t0) * 1000.0)
        assert r.status == "disabled"
    svc_off.shutdown(wait=True)

    # 5. Fresh pool: non-blocking submit_shadow() + queue saturation burst
    svc_burst = EmailShadowScoringService(enabled=True, max_workers=2, max_inflight=8)
    assert svc_burst._ensure_loaded() is None
    sub_ms: List[float] = []
    counts = {"queued": 0, "queue_full": 0, "other": 0}
    for i in range(sample_n):
        t0 = time.perf_counter()
        r = svc_burst.submit_shadow(email_text=sample, tenant_id="burst", event_ref=f"b{i}")
        sub_ms.append((time.perf_counter() - t0) * 1000.0)
        if r.status in counts:
            counts[r.status] += 1
        else:
            counts["other"] += 1
    svc_burst.shutdown(wait=True)
    burst_metrics = svc_burst.get_tenant_metrics("burst")

    # 6. Recovery after a slow/timed-out worker finishes
    svc_rec = EmailShadowScoringService(enabled=True, max_workers=1, max_inflight=1, timeout_ms=50.0)
    assert svc_rec._ensure_loaded() is None
    orig_model = svc_rec._model
    release = threading.Event()

    class SlowOnce:
        def predict_proba(self, _X):
            release.wait(timeout=1.0)
            return [[0.7, 0.3]]

    svc_rec._model = SlowOnce()
    r_timeout = svc_rec.score(email_text=sample, tenant_id="rec", event_ref="slow")
    assert r_timeout.status == "timeout"
    r_full = svc_rec.submit_shadow(email_text=sample, tenant_id="rec", event_ref="blocked")
    assert r_full.status == "queue_full"
    release.set()
    time.sleep(0.15)  # allow worker to finish and release permit
    svc_rec._model = orig_model
    svc_rec.timeout_ms = 500.0
    r_recovered = svc_rec.score(email_text=sample, tenant_id="rec", event_ref="after")
    svc_rec.shutdown(wait=True)

    out = {
        "warmup_count": warmup_n,
        "sample_count": sample_n,
        "cold_load_ms": round(cold_load_ms, 3),
        "warm_tfidf_transform": stats(tfidf_ms),
        "warm_classifier_predict_proba": stats(clf_ms),
        "warm_total_direct_inference": stats(total_inf_ms),
        "e2e_score_completed_ok": {
            "caller_wait": stats(e2e_ms),
            "worker_reported_p50_ms": e2e_metrics["latency_ms_p50"],
            "worker_reported_p95_ms": e2e_metrics["latency_ms_p95"],
            "successful_tasks": ok_count,
            "failed_tasks": e2e_metrics["failed_inferences"],
            "queue_dropped": e2e_metrics["queue_dropped"],
        },
        "disabled_submit_shadow": stats(off_ms),
        "burst_submit_shadow_nonblocking": {
            "submit_latency": stats(sub_ms),
            "status_counts": counts,
            "completed_in_pool": burst_metrics["successful_inferences"],
            "failed_in_pool": burst_metrics["failed_inferences"],
            "queue_dropped": burst_metrics["queue_dropped"],
        },
        "recovery_after_timeout": {
            "first_call_status": r_timeout.status,
            "during_hang_submit_status": r_full.status,
            "post_release_status": r_recovered.status,
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
