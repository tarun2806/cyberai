# Operational Reliability Verification

## 1. Benchmark Ambiguity Resolved
The previous `0.020 ms` `score()` figure measured `QUEUE_FULL` rejection after a saturation burst. Re-measured on a clean pool with `warmup=10, n=100` (`backend/scripts/benchmark_email_shadow.py`):
- **Actual warm direct inference:** `p50 = 0.5722 ms`, `p95 = 0.9542 ms`, `max = 1.7551 ms`.
- **Completed end-to-end `score()` (`100/100 ok`):** caller wait `p50 = 0.7687 ms`, `p95 = 1.7126 ms`, `max = 2.3431 ms`.
- **Cold artifact load (SHA-256 + `joblib.load`):** `3,492.78 ms` (one-time per process when enabled).

## 2. Exit Code 139 Root Cause (Isolated & Proven)
Running the frontend tools **independently** inside the macOS sandbox:
- `cd frontend && npx vitest run` → `ERROR: SecItemCopyMatching failed -50` → **`VITEST_RC=139`**
- `cd frontend && npx tsc --noEmit` → `ERROR: SecItemCopyMatching failed -50` → **`TSC_RC=139`**

Running the identical commands **outside the macOS sandbox** exited `0` (`6/6` Vitest, `tsc --noEmit` clean, `next build` `17/17` static pages).
**Conclusion:** Exit code `139` is caused by the macOS sandbox blocking Keychain (`SecItemCopyMatching`) during Node.js startup — **not** a CyberAI code defect or native package bug.

## 3. Worker Lifecycle & Recovery Verified
- `test_email_shadow_lifecycle.py`: `4/4 passed` (`1.51s`) covering startup/shutdown cycles, permit release on exception, recovery after timeout, and in-flight shutdown.

## 4. Final Distinction
- **Verified guarantees:** default disabled, non-blocking API hook, bounded pool/semaphore, SHA-256 + non-symlink allowlist, keyed tenant-separated HMAC-SHA256 `event_ref`, zero PII logging, no SOAR imports, `27/27` production artifacts unchanged.
- **Known limitations:** CPython cannot preempt threads stuck in C extensions; observations are in-memory (`deque(maxlen=1000)`); cold load takes ~`3.5 s` on first enabled request; no real `2023–2026` paired email benchmark exists yet.
- **Operational risk:** low while disabled (default); moderate cold-load spike if enabled lazily on the first live request rather than pre-warmed at startup.
