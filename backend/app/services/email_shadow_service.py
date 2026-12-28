"""Isolated, optional shadow-scoring service for research email candidate tfidf_logreg_w12.

STRICT GUARANTEES:
- Disabled by default (`EMAIL_SHADOW_SCORING_ENABLED=false`).
- Observational ONLY: never modifies production scores, verdicts, risk, SOAR, or API responses.
- Verifies explicit allowlisted non-symlink path + SHA-256 checksums before loading joblib artifacts.
- Keyed tenant-separated HMAC-SHA256 for pseudonymous `event_ref` (fails closed if secret missing).
- Never stores or logs raw email bodies, headers, sender addresses, credentials, or PII.
- Bounded ThreadPoolExecutor + bounded in-flight semaphore for concurrency & queue saturation control.
- Tenant-isolated bounded ring buffer for comparison metrics.

CONCURRENCY NOTE:
- `submit_shadow()` is non-blocking fire-and-forget for the production API hot path.
- `score()` bounds caller wait time via `future.result(timeout=...)`.
- CPython cannot forcibly kill a thread stuck inside a C extension; bounded workers + semaphore
  guarantee production request threads never wait indefinitely and resource growth stays capped.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import math
import threading
import time
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional

import joblib
import numpy as np

from ..config.settings import Settings

logger = logging.getLogger("Cyberai.EmailShadow")

REPO_ROOT = Path(__file__).resolve().parents[3]
APPROVED_CANDIDATE_ROOT = (REPO_ROOT / "artifacts" / "training_candidates" / "email_phase" / "models").resolve()
DEFAULT_MANIFEST_PATH = (
    REPO_ROOT / "artifacts" / "training_candidates" / "email_phase" / "reports" / "candidate_artifact_manifest.json"
).resolve()

DEFAULT_VECTORIZER_NAME = "email_tfidf_meajor_v1.pkl"
DEFAULT_MODEL_NAME = "tfidf_logreg_w12_meajor.pkl"


@dataclass(frozen=True)
class ShadowEmailResult:
    status: str
    probability: float | None
    predicted_label: int | None
    model_version: str
    error_code: str | None = None
    latency_ms: float | None = None


@dataclass(frozen=True)
class EmailShadowObservation:
    tenant_id: str
    event_ref: str
    timestamp_utc: str
    model_version: str
    production_score: float | None
    production_label: int | None
    candidate_probability: float | None
    candidate_label: int | None
    status: str
    error_code: str | None
    latency_ms: float | None
    verified_label: int | None = None


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class EmailShadowScoringService:
    """Read-only, failure-isolated, bounded-concurrency shadow scorer for `tfidf_logreg_w12`."""

    def __init__(
        self,
        *,
        enabled: Optional[bool] = None,
        model_version: Optional[str] = None,
        threshold: Optional[float] = None,
        timeout_ms: Optional[float] = None,
        max_workers: Optional[int] = None,
        max_inflight: Optional[int] = None,
        max_records_per_tenant: Optional[int] = None,
        hmac_secret: Optional[str] = None,
        vectorizer_path: Optional[Path] = None,
        model_path: Optional[Path] = None,
        manifest_path: Optional[Path] = None,
    ) -> None:
        settings = Settings()
        self.enabled = settings.EMAIL_SHADOW_SCORING_ENABLED if enabled is None else bool(enabled)
        self.model_version = model_version or settings.EMAIL_SHADOW_MODEL_VERSION
        self.threshold = float(settings.EMAIL_SHADOW_THRESHOLD if threshold is None else threshold)
        self.timeout_ms = float(settings.EMAIL_SHADOW_TIMEOUT_MS if timeout_ms is None else timeout_ms)
        self.max_workers = max(1, int(settings.EMAIL_SHADOW_MAX_WORKERS if max_workers is None else max_workers))
        self.max_inflight = max(1, int(settings.EMAIL_SHADOW_MAX_INFLIGHT if max_inflight is None else max_inflight))
        self.max_records_per_tenant = int(
            settings.EMAIL_SHADOW_MAX_RECORDS_PER_TENANT
            if max_records_per_tenant is None
            else max_records_per_tenant
        )
        self._hmac_secret = settings.SECRET_KEY if hmac_secret is None else hmac_secret

        # Preserve raw paths to detect symlinks before calling resolve()
        self._raw_vectorizer_path = (
            Path(vectorizer_path)
            if vectorizer_path is not None
            else (APPROVED_CANDIDATE_ROOT / DEFAULT_VECTORIZER_NAME)
        )
        self._raw_model_path = (
            Path(model_path)
            if model_path is not None
            else (APPROVED_CANDIDATE_ROOT / DEFAULT_MODEL_NAME)
        )
        self.vectorizer_path = self._raw_vectorizer_path.resolve()
        self.model_path = self._raw_model_path.resolve()
        self.manifest_path = Path(manifest_path).resolve() if manifest_path is not None else DEFAULT_MANIFEST_PATH

        self._lock = threading.Lock()
        self._inflight = threading.BoundedSemaphore(self.max_inflight)
        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="email-shadow",
        )
        self._closed = False
        self._vectorizer: Any = None
        self._model: Any = None
        self._load_error: Optional[str] = None
        self._loaded = False
        self._observations: Dict[str, Deque[EmailShadowObservation]] = {}
        self._queue_dropped_counts: Dict[str, int] = {}

    def shutdown(self, wait: bool = False) -> None:
        """Safely shut down the shadow worker pool."""
        with self._lock:
            self._closed = True
        self._executor.shutdown(wait=wait, cancel_futures=True)

    def _compute_event_ref(self, tenant_id: str, email_text: str, explicit_ref: Optional[str]) -> Optional[str]:
        """Tenant-separated keyed HMAC-SHA256. Fails closed if secret is empty."""
        if not self._hmac_secret or not isinstance(self._hmac_secret, str):
            return None
        tenant_key = hmac.new(
            self._hmac_secret.encode("utf-8"),
            f"cyberai-shadow-event-ref:{tenant_id}".encode("utf-8"),
            hashlib.sha256,
        ).digest()
        msg = f"{explicit_ref}" if explicit_ref else f"{len(email_text)}:{time.time_ns()}"
        return hmac.new(tenant_key, msg.encode("utf-8"), hashlib.sha256).hexdigest()[:16]

    def _is_allowlisted_non_symlink(self, raw_path: Path, resolved_path: Path) -> bool:
        if raw_path.is_symlink():
            return False
        try:
            resolved_path.relative_to(APPROVED_CANDIDATE_ROOT)
            return True
        except ValueError:
            return False

    def _expected_hashes(self) -> tuple[Dict[str, str], Optional[str]]:
        if not self.manifest_path.exists():
            return {}, "MANIFEST_MISSING"
        try:
            data = json.loads(self.manifest_path.read_text())
            if not isinstance(data, dict) or not isinstance(data.get("artifacts"), list):
                return {}, "MANIFEST_MALFORMED"
            hashes = {
                entry["name"]: entry["sha256"]
                for entry in data["artifacts"]
                if isinstance(entry, dict) and isinstance(entry.get("name"), str) and isinstance(entry.get("sha256"), str)
            }
            return hashes, None
        except Exception:
            return {}, "MANIFEST_MALFORMED"

    def _ensure_loaded(self) -> Optional[str]:
        if self._loaded:
            return self._load_error
        with self._lock:
            if self._loaded:
                return self._load_error
            try:
                if not self._is_allowlisted_non_symlink(self._raw_vectorizer_path, self.vectorizer_path):
                    self._load_error = "UNTRUSTED_ARTIFACT_PATH"
                    return self._load_error
                if not self._is_allowlisted_non_symlink(self._raw_model_path, self.model_path):
                    self._load_error = "UNTRUSTED_ARTIFACT_PATH"
                    return self._load_error

                if not self.vectorizer_path.exists() or not self.model_path.exists():
                    self._load_error = "MISSING_CANDIDATE_ARTIFACT"
                    return self._load_error

                expected, manifest_err = self._expected_hashes()
                if manifest_err:
                    self._load_error = manifest_err
                    return self._load_error

                exp_vec = expected.get(self.vectorizer_path.name)
                exp_mod = expected.get(self.model_path.name)
                if not exp_vec or not exp_mod:
                    self._load_error = "MANIFEST_ENTRY_MISSING"
                    return self._load_error

                if _sha256_file(self.vectorizer_path) != exp_vec:
                    self._load_error = "VECTORIZER_CHECKSUM_MISMATCH"
                    return self._load_error

                if _sha256_file(self.model_path) != exp_mod:
                    self._load_error = "MODEL_CHECKSUM_MISMATCH"
                    return self._load_error

                vec = joblib.load(self.vectorizer_path)
                mod = joblib.load(self.model_path)

                if not hasattr(vec, "transform") or not hasattr(mod, "predict_proba"):
                    self._load_error = "INCOMPATIBLE_ARTIFACT_INTERFACE"
                    return self._load_error

                self._vectorizer = vec
                self._model = mod
                self._load_error = None
            except Exception:
                logger.warning("Email shadow artifact initialization failed")
                self._load_error = "ARTIFACT_LOAD_ERROR"
            finally:
                self._loaded = True
            return self._load_error

    def _record(self, obs: EmailShadowObservation) -> None:
        with self._lock:
            buf = self._observations.get(obs.tenant_id)
            if buf is None:
                buf = deque(maxlen=self.max_records_per_tenant)
                self._observations[obs.tenant_id] = buf
            buf.append(obs)

    def _inc_dropped(self, tenant_id: str) -> None:
        with self._lock:
            self._queue_dropped_counts[tenant_id] = self._queue_dropped_counts.get(tenant_id, 0) + 1

    def _run_inference_worker(
        self,
        *,
        safe_tenant: str,
        normalized: str,
        ev_ref: str,
        production_score: Optional[float],
        production_label: Optional[int],
    ) -> ShadowEmailResult:
        t0 = time.perf_counter()
        try:
            X = self._vectorizer.transform([normalized])
            probs = self._model.predict_proba(X)
            prob = float(probs[0][1])
            latency_ms = (time.perf_counter() - t0) * 1000.0
            if not math.isfinite(prob) or not (0.0 <= prob <= 1.0):
                raise ValueError("INVALID_PROBABILITY")
            pred = int(prob >= self.threshold)
            res = ShadowEmailResult(
                status="ok",
                probability=round(prob, 6),
                predicted_label=pred,
                model_version=self.model_version,
                latency_ms=round(latency_ms, 3),
            )
        except Exception:
            latency_ms = (time.perf_counter() - t0) * 1000.0
            tenant_tag = hashlib.sha256(safe_tenant.encode("utf-8")).hexdigest()[:8]
            logger.warning("Email shadow inference failed for tenant_ref=%s", tenant_tag)
            res = ShadowEmailResult(
                status="error",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="INFERENCE_EXCEPTION",
                latency_ms=round(latency_ms, 3),
            )
        finally:
            self._inflight.release()

        self._record(
            EmailShadowObservation(
                tenant_id=safe_tenant,
                event_ref=ev_ref,
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
                model_version=self.model_version,
                production_score=production_score,
                production_label=production_label,
                candidate_probability=res.probability,
                candidate_label=res.predicted_label,
                status=res.status,
                error_code=res.error_code,
                latency_ms=res.latency_ms,
            )
        )
        return res

    def _preflight(
        self,
        *,
        email_text: Any,
        tenant_id: str,
        explicit_ref: Optional[str],
    ) -> tuple[Optional[str], Optional[str], Optional[ShadowEmailResult]]:
        safe_tenant = (tenant_id or "").strip()
        if not safe_tenant:
            return None, None, ShadowEmailResult(
                status="error",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="MISSING_TENANT_ID",
            )
        if not self.enabled:
            return safe_tenant, None, ShadowEmailResult(
                status="disabled",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
            )
        ev_ref = self._compute_event_ref(safe_tenant, email_text if isinstance(email_text, str) else "", explicit_ref)
        if ev_ref is None:
            return safe_tenant, None, ShadowEmailResult(
                status="unavailable",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="MISSING_HMAC_SECRET",
            )
        if not isinstance(email_text, str) or not email_text.strip():
            res = ShadowEmailResult(
                status="invalid_input",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="INVALID_EMAIL_TEXT",
            )
            self._record(
                EmailShadowObservation(
                    tenant_id=safe_tenant,
                    event_ref=ev_ref,
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    model_version=self.model_version,
                    production_score=None,
                    production_label=None,
                    candidate_probability=None,
                    candidate_label=None,
                    status=res.status,
                    error_code=res.error_code,
                    latency_ms=None,
                )
            )
            return safe_tenant, ev_ref, res
        load_err = self._ensure_loaded()
        if load_err:
            res = ShadowEmailResult(
                status="unavailable",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code=load_err,
            )
            self._record(
                EmailShadowObservation(
                    tenant_id=safe_tenant,
                    event_ref=ev_ref,
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    model_version=self.model_version,
                    production_score=None,
                    production_label=None,
                    candidate_probability=None,
                    candidate_label=None,
                    status=res.status,
                    error_code=res.error_code,
                    latency_ms=None,
                )
            )
            return safe_tenant, ev_ref, res
        return safe_tenant, ev_ref, None

    def submit_shadow(
        self,
        *,
        email_text: Any,
        tenant_id: str,
        production_score: Optional[float] = None,
        production_label: Optional[int] = None,
        event_ref: Optional[str] = None,
    ) -> ShadowEmailResult:
        """Non-blocking fire-and-forget submission for the production API hot path."""
        safe_tenant, ev_ref, early = self._preflight(
            email_text=email_text, tenant_id=tenant_id, explicit_ref=event_ref
        )
        if early is not None:
            return early
        assert safe_tenant is not None and ev_ref is not None
        if self._closed:
            return ShadowEmailResult(
                status="unavailable",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="SERVICE_CLOSED",
            )
        if not self._inflight.acquire(blocking=False):
            self._inc_dropped(safe_tenant)
            return ShadowEmailResult(
                status="queue_full",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="QUEUE_FULL",
            )
        normalized = email_text.strip().lower()
        try:
            self._executor.submit(
                self._run_inference_worker,
                safe_tenant=safe_tenant,
                normalized=normalized,
                ev_ref=ev_ref,
                production_score=production_score,
                production_label=production_label,
            )
        except Exception:
            self._inflight.release()
            self._inc_dropped(safe_tenant)
            return ShadowEmailResult(
                status="unavailable",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="EXECUTOR_SUBMIT_FAILED",
            )
        return ShadowEmailResult(
            status="queued",
            probability=None,
            predicted_label=None,
            model_version=self.model_version,
        )

    def score(
        self,
        *,
        email_text: Any,
        tenant_id: str,
        production_score: Optional[float] = None,
        production_label: Optional[int] = None,
        event_ref: Optional[str] = None,
    ) -> ShadowEmailResult:
        """Bounded-wait observational scoring on the isolated worker pool. Never raises."""
        safe_tenant, ev_ref, early = self._preflight(
            email_text=email_text, tenant_id=tenant_id, explicit_ref=event_ref
        )
        if early is not None:
            return early
        assert safe_tenant is not None and ev_ref is not None
        if self._closed:
            return ShadowEmailResult(
                status="unavailable",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="SERVICE_CLOSED",
            )
        if not self._inflight.acquire(blocking=False):
            self._inc_dropped(safe_tenant)
            return ShadowEmailResult(
                status="queue_full",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="QUEUE_FULL",
            )
        normalized = email_text.strip().lower()
        try:
            future = self._executor.submit(
                self._run_inference_worker,
                safe_tenant=safe_tenant,
                normalized=normalized,
                ev_ref=ev_ref,
                production_score=production_score,
                production_label=production_label,
            )
        except Exception:
            self._inflight.release()
            self._inc_dropped(safe_tenant)
            return ShadowEmailResult(
                status="unavailable",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="EXECUTOR_SUBMIT_FAILED",
            )

        timeout_s = max(0.001, self.timeout_ms / 1000.0)
        try:
            return future.result(timeout=timeout_s)
        except FuturesTimeoutError:
            res = ShadowEmailResult(
                status="timeout",
                probability=None,
                predicted_label=None,
                model_version=self.model_version,
                error_code="INFERENCE_TIMEOUT_EXCEEDED",
            )
            self._record(
                EmailShadowObservation(
                    tenant_id=safe_tenant,
                    event_ref=ev_ref,
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    model_version=self.model_version,
                    production_score=production_score,
                    production_label=production_label,
                    candidate_probability=None,
                    candidate_label=None,
                    status=res.status,
                    error_code=res.error_code,
                    latency_ms=None,
                )
            )
            return res

    def record_human_review(self, *, tenant_id: str, event_ref: str, verified_label: int) -> bool:
        """Attach a verified human-reviewed label (0 or 1) strictly within the owning tenant."""
        if verified_label not in (0, 1):
            raise ValueError("verified_label must be 0 or 1")
        with self._lock:
            buf = self._observations.get(tenant_id)
            if not buf:
                return False
            updated = False
            new_buf: Deque[EmailShadowObservation] = deque(maxlen=self.max_records_per_tenant)
            for obs in buf:
                if obs.event_ref == event_ref and obs.tenant_id == tenant_id and not updated:
                    new_buf.append(EmailShadowObservation(**{**obs.__dict__, "verified_label": verified_label}))
                    updated = True
                else:
                    new_buf.append(obs)
            self._observations[tenant_id] = new_buf
            return updated

    def get_tenant_observations(self, tenant_id: str) -> List[EmailShadowObservation]:
        """Return observations strictly scoped to the requested tenant."""
        with self._lock:
            return list(self._observations.get(tenant_id, ()))

    def get_tenant_metrics(self, tenant_id: str) -> Dict[str, Any]:
        """Compute tenant-isolated shadow comparison metrics without fabricating accuracy."""
        obs = self.get_tenant_observations(tenant_id)
        with self._lock:
            dropped = self._queue_dropped_counts.get(tenant_id, 0)
        total = len(obs)
        ok_obs = [o for o in obs if o.status == "ok"]
        failed = [o for o in obs if o.status in ("error", "unavailable", "timeout", "invalid_input")]
        comparable = [o for o in ok_obs if o.production_label is not None and o.candidate_label is not None]
        agreements = sum(1 for o in comparable if o.production_label == o.candidate_label)
        deltas = [
            o.candidate_probability - o.production_score
            for o in ok_obs
            if o.production_score is not None and o.candidate_probability is not None
        ]
        latencies = [o.latency_ms for o in ok_obs if o.latency_ms is not None]
        version_counts = dict(Counter(o.model_version for o in obs))

        reviewed = [o for o in ok_obs if o.verified_label in (0, 1) and o.candidate_label is not None]
        tp = sum(1 for o in reviewed if o.verified_label == 1 and o.candidate_label == 1)
        tn = sum(1 for o in reviewed if o.verified_label == 0 and o.candidate_label == 0)
        fp = sum(1 for o in reviewed if o.verified_label == 0 and o.candidate_label == 1)
        fn = sum(1 for o in reviewed if o.verified_label == 1 and o.candidate_label == 0)

        return {
            "tenant_id": tenant_id,
            "total_observations": total,
            "successful_inferences": len(ok_obs),
            "failed_inferences": len(failed),
            "queue_dropped": dropped,
            "prediction_agreement_count": agreements,
            "comparable_count": len(comparable),
            "prediction_agreement_rate": round(agreements / len(comparable), 4) if comparable else None,
            "score_delta_mean": round(float(np.mean(deltas)), 4) if deltas else None,
            "latency_ms_p50": round(float(np.percentile(latencies, 50)), 3) if latencies else None,
            "latency_ms_p95": round(float(np.percentile(latencies, 95)), 3) if latencies else None,
            "model_version_distribution": version_counts,
            "verified_human_reviews": len(reviewed),
            "verified_outcomes": {"tp": tp, "tn": tn, "fp": fp, "fn": fn} if reviewed else None,
            "note": "Historical benchmark metrics are strictly separate. Real-world precision/recall/accuracy are not computed without verified human labels.",
        }


_singleton_service: Optional[EmailShadowScoringService] = None


def get_email_shadow_service() -> EmailShadowScoringService:
    global _singleton_service
    if _singleton_service is None:
        _singleton_service = EmailShadowScoringService()
    return _singleton_service
