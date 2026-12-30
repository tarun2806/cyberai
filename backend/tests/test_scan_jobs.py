"""Unit tests for tenant-scoped malware scan job queue."""
import asyncio

import pytest

from app.services.scan_jobs import ScanJobStore


def test_enqueue_dedup_and_tenant_isolation():
    store = ScanJobStore()
    j1 = store.enqueue(
        tenant_id="t1", sha256="abc123", object_key="quarantine/t1/abc123", filename="a.exe", size_bytes=10
    )
    j2 = store.enqueue(
        tenant_id="t1", sha256="abc123", object_key="quarantine/t1/abc123", filename="a.exe", size_bytes=10
    )
    assert j1.job_id == j2.job_id
    assert j2.deduplicated is True

    # Cross-tenant isolation: t2 cannot view or cancel t1's job
    assert store.get("t2", j1.job_id) is None
    assert store.cancel("t2", j1.job_id) is None
    assert store.get("t1", j1.job_id) is not None


def test_cancel_queued_job():
    store = ScanJobStore()
    job = store.enqueue(
        tenant_id="t1", sha256="def456", object_key="quarantine/t1/def456", filename="b.pdf", size_bytes=20
    )
    cancelled = store.cancel("t1", job.job_id)
    assert cancelled is not None and cancelled.status == "cancelled"
    assert store.dequeue() is None


@pytest.mark.asyncio
async def test_retry_then_dead_letter():
    store = ScanJobStore()
    job = store.enqueue(
        tenant_id="t1",
        sha256="err999",
        object_key="quarantine/t1/err999",
        filename="c.bin",
        size_bytes=5,
        max_retries=2,
    )

    async def failing_handler(_job):
        raise RuntimeError("boom")

    first = await store.process_next(failing_handler)
    assert first is not None and first.status == "queued" and first.attempts == 1

    second = await store.process_next(failing_handler)
    assert second is not None and second.status == "dead_letter" and second.attempts == 2


@pytest.mark.asyncio
async def test_successful_job_completion():
    store = ScanJobStore()
    store.enqueue(
        tenant_id="t1", sha256="ok777", object_key="quarantine/t1/ok777", filename="d.png", size_bytes=42
    )

    async def ok_handler(_job):
        await asyncio.sleep(0)
        return {"verdict": "UNAVAILABLE", "policy": "alert_only"}

    done = await store.process_next(ok_handler)
    assert done is not None and done.status == "completed"
    assert done.result == {"verdict": "UNAVAILABLE", "policy": "alert_only"}
