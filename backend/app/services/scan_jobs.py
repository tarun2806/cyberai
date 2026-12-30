"""Tenant-scoped background malware scan job queue (ARQ/Redis-ready).

Provides:
- Tenant-scoped `scan_<id>` identifiers
- Deduplication by `(tenant_id, sha256)` for active/completed jobs
- Retry limits, timeout limits, and terminal dead-letter state
- Explicit cancellation and status tracking
- Strict tenant isolation on read/cancel operations
"""
from __future__ import annotations

import asyncio
import json
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional

JOB_STATUSES = frozenset({"queued", "running", "completed", "failed", "cancelled", "dead_letter"})


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ScanJob:
    job_id: str
    tenant_id: str
    sha256: str
    object_key: str
    filename: str
    size_bytes: int
    status: str = "queued"
    attempts: int = 0
    max_retries: int = 3
    timeout_seconds: float = 120.0
    created_at: str = field(default_factory=_utc_iso)
    updated_at: str = field(default_factory=_utc_iso)
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    deduplicated: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ScanJobStore:
    """Thread-safe tenant-scoped scan job store with optional Redis mirroring."""

    def __init__(self, redis_client=None) -> None:
        self._lock = threading.Lock()
        self._jobs: Dict[str, ScanJob] = {}
        self._dedup: Dict[tuple[str, str], str] = {}
        self._queue: List[str] = []
        self._redis = redis_client

    def _mirror(self, job: ScanJob) -> None:
        if self._redis is None:
            return
        try:
            key = f"cyberai:scan_job:{job.tenant_id}:{job.job_id}"
            self._redis.set(key, json.dumps(job.to_dict()), ex=86400)
        except Exception:
            pass

    def enqueue(
        self,
        *,
        tenant_id: str,
        sha256: str,
        object_key: str,
        filename: str,
        size_bytes: int,
        max_retries: int = 3,
        timeout_seconds: float = 120.0,
    ) -> ScanJob:
        if not tenant_id:
            raise ValueError("tenant_id is required to enqueue a scan job.")
        dedup_key = (tenant_id, sha256)
        with self._lock:
            existing_id = self._dedup.get(dedup_key)
            if existing_id and existing_id in self._jobs:
                existing = self._jobs[existing_id]
                if existing.status in ("queued", "running", "completed"):
                    existing.deduplicated = True
                    return existing

            job_id = f"scan_{uuid.uuid4().hex[:16]}"
            job = ScanJob(
                job_id=job_id,
                tenant_id=tenant_id,
                sha256=sha256,
                object_key=object_key,
                filename=filename,
                size_bytes=size_bytes,
                max_retries=max(1, int(max_retries)),
                timeout_seconds=max(1.0, float(timeout_seconds)),
            )
            self._jobs[job_id] = job
            self._dedup[dedup_key] = job_id
            self._queue.append(job_id)
            self._mirror(job)
            return job

    def get(self, tenant_id: str, job_id: str) -> Optional[ScanJob]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != tenant_id:
                return None
            return job

    def cancel(self, tenant_id: str, job_id: str) -> Optional[ScanJob]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.tenant_id != tenant_id:
                return None
            if job.status in ("completed", "failed", "dead_letter", "cancelled"):
                return job
            job.status = "cancelled"
            job.updated_at = _utc_iso()
            if job_id in self._queue:
                self._queue.remove(job_id)
            self._mirror(job)
            return job

    def dequeue(self) -> Optional[ScanJob]:
        with self._lock:
            while self._queue:
                job_id = self._queue.pop(0)
                job = self._jobs.get(job_id)
                if job is None or job.status != "queued":
                    continue
                job.status = "running"
                job.attempts += 1
                job.updated_at = _utc_iso()
                self._mirror(job)
                return job
            return None

    async def process_next(
        self,
        handler: Callable[[ScanJob], Coroutine[Any, Any, Dict[str, Any]]],
    ) -> Optional[ScanJob]:
        """Run one queued job with timeout, retry limit, and dead-letter handling."""
        job = self.dequeue()
        if job is None:
            return None
        try:
            res = await asyncio.wait_for(handler(job), timeout=job.timeout_seconds)
            with self._lock:
                if job.status == "cancelled":
                    return job
                job.status = "completed"
                job.result = res
                job.error = None
                job.updated_at = _utc_iso()
                self._mirror(job)
                return job
        except asyncio.TimeoutError:
            err = f"Job timed out after {job.timeout_seconds}s"
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"

        with self._lock:
            if job.status == "cancelled":
                return job
            job.error = err
            job.updated_at = _utc_iso()
            if job.attempts < job.max_retries:
                job.status = "queued"
                self._queue.append(job.job_id)
            else:
                job.status = "dead_letter"
            self._mirror(job)
            return job


_DEFAULT_JOB_STORE: Optional[ScanJobStore] = None


def get_scan_job_store() -> ScanJobStore:
    global _DEFAULT_JOB_STORE
    if _DEFAULT_JOB_STORE is None:
        _DEFAULT_JOB_STORE = ScanJobStore()
    return _DEFAULT_JOB_STORE
