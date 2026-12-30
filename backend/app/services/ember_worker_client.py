"""Bounded subprocess client for the isolated .venv-ember PE feature-extraction worker.

Security guarantees:
- Always uses shell=False with an explicit argument array.
- Bounded concurrency via asyncio.Semaphore.
- Strict timeout with process kill + reap.
- Bounded stdout capture (max 5 MiB) to prevent memory exhaustion.
- Restrictive 0o600 temp files cleaned up unconditionally on success/error/cancel/timeout.
- Independently validates worker JSON output (status, feature_version, count, finite floats).
- Never leaks internal filesystem paths or stack traces in raised errors or status responses.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .malware_feature_extractor import (
    EMBER_V2_FEATURE_COUNT,
    EMBER_V2_FEATURE_NAMES,
    MAX_MALWARE_UPLOAD_BYTES,
    MalwareFeatureExtractionError,
    is_pe_file,
)

_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_WORKER_PYTHON = _REPO_ROOT / ".venv-ember" / "bin" / "python"
DEFAULT_WORKER_SCRIPT = _REPO_ROOT / "backend" / "training" / "malware" / "ember_worker.py"
MAX_WORKER_STDOUT_BYTES = 5 * 1024 * 1024  # 5 MiB


def validate_worker_payload(raw_bytes: bytes) -> List[float]:
    """Independently validate the isolated worker's JSON IPC response."""
    if len(raw_bytes) > MAX_WORKER_STDOUT_BYTES:
        raise MalwareFeatureExtractionError("Worker output exceeded size limit", code="INVALID_OUTPUT")
    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MalwareFeatureExtractionError("Malformed worker response", code="INVALID_OUTPUT") from exc

    if not isinstance(payload, dict):
        raise MalwareFeatureExtractionError("Worker payload is not an object", code="INVALID_OUTPUT")
    if payload.get("status") != "success":
        reason = payload.get("reason_code")
        safe_code = reason if isinstance(reason, str) and reason.isupper() and len(reason) <= 40 else "EXTRACTION_FAILED"
        raise MalwareFeatureExtractionError("EMBER worker failed", code=safe_code)
    if payload.get("feature_version") != 2:
        raise MalwareFeatureExtractionError("Unexpected worker feature version", code="UNSUPPORTED_FEATURE_VERSION")
    if payload.get("feature_count") != EMBER_V2_FEATURE_COUNT:
        raise MalwareFeatureExtractionError("Unexpected worker feature count", code="FEATURE_CONTRACT_MISMATCH")

    feats = payload.get("features")
    if not isinstance(feats, list) or len(feats) != EMBER_V2_FEATURE_COUNT:
        raise MalwareFeatureExtractionError("Worker feature vector length mismatch", code="FEATURE_CONTRACT_MISMATCH")

    validated: List[float] = []
    for val in feats:
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise MalwareFeatureExtractionError("Worker returned non-numeric feature", code="INVALID_FEATURE_VALUES")
        fval = float(val)
        if not math.isfinite(fval):
            raise MalwareFeatureExtractionError("Worker returned non-finite feature", code="NON_FINITE_FEATURES")
        validated.append(fval)
    return validated


class EmberWorkerClient:
    """Async bounded subprocess orchestrator for genuine EMBER v2 extraction."""

    def __init__(
        self,
        *,
        worker_python: Optional[Path] = None,
        worker_script: Optional[Path] = None,
        max_concurrency: int = 2,
    ) -> None:
        env_py = os.getenv("EMBER_WORKER_PYTHON")
        self._python = Path(env_py) if env_py else (worker_python or DEFAULT_WORKER_PYTHON)
        self._script = worker_script or DEFAULT_WORKER_SCRIPT
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._probe_cache: Optional[Dict[str, Any]] = None
        self._probe_cache_ts: float = 0.0

    def is_available(self) -> bool:
        """Return True iff the isolated worker interpreter and script exist as regular files."""
        return self._python.is_file() and self._script.is_file()

    def get_status(self) -> Dict[str, Any]:
        """Return sanitized availability metadata without leaking internal filesystem paths."""
        avail = self.is_available()
        return {
            "worker_available": avail,
            "extractor_version": "ember-0.1.0" if avail else None,
            "feature_version": 2,
            "expected_feature_count": EMBER_V2_FEATURE_COUNT,
        }

    async def probe_health(
        self,
        *,
        ttl_seconds: float = 60.0,
        # Cold .venv-ember interpreter start + lief/ember/sklearn imports can
        # exceed 30s on first run (AV scanning, slow disks); 60s is still a
        # genuine bounded timeout, not a hang mask.
        timeout_seconds: float = 60.0,
        force: bool = False,
    ) -> Dict[str, Any]:
        """Run a bounded, TTL-cached runtime health probe against the isolated worker.

        Verifies actual Python runtime imports, EMBER feature version 2, and the 2,381-feature
        contract instead of assuming health from file existence alone.
        """
        now = time.monotonic()
        if not force and self._probe_cache is not None and (now - self._probe_cache_ts) < ttl_seconds:
            return dict(self._probe_cache)

        if not self.is_available():
            result = {
                "worker_available": False,
                "healthy": False,
                "extractor_version": None,
                "feature_version": 2,
                "expected_feature_count": EMBER_V2_FEATURE_COUNT,
                "reason_code": "WORKER_NOT_INSTALLED",
                "probed_at_monotonic": now,
            }
            self._probe_cache = result
            self._probe_cache_ts = now
            return dict(result)

        async with self._semaphore:
            proc: Optional[asyncio.subprocess.Process] = None
            try:
                proc = await asyncio.create_subprocess_exec(
                    str(self._python),
                    str(self._script),
                    "--probe",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL,
                    stdin=asyncio.subprocess.DEVNULL,
                )
                stdout_data, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout_seconds)
                payload = json.loads(stdout_data.decode("utf-8")) if stdout_data else {}
                ok = (
                    proc.returncode == 0
                    and isinstance(payload, dict)
                    and payload.get("status") == "success"
                    and payload.get("feature_version") == 2
                    and payload.get("feature_count") == EMBER_V2_FEATURE_COUNT
                )
                raw_reason = payload.get("reason_code") if isinstance(payload, dict) else None
                safe_reason = (
                    raw_reason
                    if isinstance(raw_reason, str) and raw_reason.isupper() and len(raw_reason) <= 40
                    else "PROBE_FAILED"
                )
                result = {
                    "worker_available": ok,
                    "healthy": ok,
                    "extractor_version": payload.get("extractor_version") if ok else None,
                    "feature_version": 2,
                    "expected_feature_count": EMBER_V2_FEATURE_COUNT,
                    "reason_code": None if ok else safe_reason,
                    "probed_at_monotonic": time.monotonic(),
                }
            except asyncio.TimeoutError:
                if proc is not None:
                    proc.kill()
                    await proc.wait()
                result = {
                    "worker_available": False,
                    "healthy": False,
                    "extractor_version": None,
                    "feature_version": 2,
                    "expected_feature_count": EMBER_V2_FEATURE_COUNT,
                    "reason_code": "PROBE_TIMEOUT",
                    "probed_at_monotonic": time.monotonic(),
                }
            except asyncio.CancelledError:
                if proc is not None:
                    proc.kill()
                    await proc.wait()
                raise
            except (UnicodeDecodeError, json.JSONDecodeError, OSError):
                result = {
                    "worker_available": False,
                    "healthy": False,
                    "extractor_version": None,
                    "feature_version": 2,
                    "expected_feature_count": EMBER_V2_FEATURE_COUNT,
                    "reason_code": "PROBE_FAILED",
                    "probed_at_monotonic": time.monotonic(),
                }

        self._probe_cache = result
        self._probe_cache_ts = time.monotonic()
        return dict(result)

    async def extract_features(
        self,
        file_bytes: bytes,
        *,
        # Each call spawns a fresh worker subprocess, so the budget must cover
        # cold interpreter start + heavy native imports (lief/ember/sklearn),
        # not just extraction itself.
        timeout_seconds: float = 90.0,
    ) -> List[float]:
        """Run genuine EMBER v2 extraction in the isolated worker and return 2,381 finite floats."""
        if not isinstance(file_bytes, (bytes, bytearray)) or len(file_bytes) == 0:
            raise MalwareFeatureExtractionError("Empty file", code="EMPTY_FILE")
        if len(file_bytes) > MAX_MALWARE_UPLOAD_BYTES:
            raise MalwareFeatureExtractionError("File too large", code="FILE_TOO_LARGE")
        if not is_pe_file(file_bytes):
            raise MalwareFeatureExtractionError("Invalid or malformed PE file", code="INVALID_PE")
        if not self.is_available():
            raise MalwareFeatureExtractionError("Isolated EMBER worker unavailable", code="EXTRACTOR_UNAVAILABLE")

        async with self._semaphore:
            tmp_path: Optional[str] = None
            proc: Optional[asyncio.subprocess.Process] = None
            try:
                fd, tmp_path = tempfile.mkstemp(prefix="cyberai_pe_", suffix=".bin")
                try:
                    os.fchmod(fd, 0o600)
                    os.write(fd, bytes(file_bytes))
                finally:
                    os.close(fd)

                proc = await asyncio.create_subprocess_exec(
                    str(self._python),
                    str(self._script),
                    "--input",
                    tmp_path,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL,
                    stdin=asyncio.subprocess.DEVNULL,
                )
                try:
                    stdout_chunks: list[bytes] = []
                    total_out = 0
                    assert proc.stdout is not None

                    async def _read_bounded() -> bytes:
                        nonlocal total_out
                        while True:
                            chunk = await proc.stdout.read(65536)
                            if not chunk:
                                break
                            total_out += len(chunk)
                            if total_out > MAX_WORKER_STDOUT_BYTES:
                                raise OverflowError("WORKER_OUTPUT_TOO_LARGE")
                            stdout_chunks.append(chunk)
                        await proc.wait()
                        return b"".join(stdout_chunks)

                    stdout_data = await asyncio.wait_for(_read_bounded(), timeout=timeout_seconds)
                except OverflowError as exc:
                    proc.kill()
                    await proc.wait()
                    raise MalwareFeatureExtractionError("Worker output exceeded size limit", code="INVALID_OUTPUT") from exc
                except asyncio.TimeoutError as exc:
                    proc.kill()
                    await proc.wait()
                    raise MalwareFeatureExtractionError("EMBER worker timed out", code="WORKER_TIMEOUT") from exc
                except asyncio.CancelledError:
                    proc.kill()
                    await proc.wait()
                    raise

                return validate_worker_payload(stdout_data)
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass

    async def extract_features_dict(
        self,
        file_bytes: bytes,
        *,
        timeout_seconds: float = 90.0,
    ) -> Dict[str, float]:
        """Return validated EMBER v2 features mapped to canonical ordered keys f1..f2381."""
        vec = await self.extract_features(file_bytes, timeout_seconds=timeout_seconds)
        return {name: val for name, val in zip(EMBER_V2_FEATURE_NAMES, vec)}
