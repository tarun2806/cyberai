# Timeout and Concurrency Verification

## Lifecycle Tests (`backend/tests/test_email_shadow_lifecycle.py` — `4/4 passed`)
1. **Repeated startup/shutdown cycles (×5):** clean execution, post-shutdown calls return `SERVICE_CLOSED`.
2. **Worker exceptions release permits:** 5 consecutive `RuntimeError` failures followed by healthy inference returning `status="ok"` (zero permit leak).
3. **Recovery after timed-out worker completes:** `timeout` → `queue_full` (while slot occupied) → `ok` (after worker finishes and releases permit).
4. **Outstanding tasks on shutdown:** `shutdown(wait=False)` marks closed and rejects new calls with `SERVICE_CLOSED`.

## Verified Guarantees vs CPython Limitation
- **Guaranteed:** Production API request threads call non-blocking `submit_shadow()` (`p95 = 0.0288 ms` under burst) and never wait on shadow inference. Worker pool (`max_workers=2`) and permits (`max_inflight=8`) stay bounded.
- **CPython limitation:** `future.result(timeout=...)` bounds the *caller's wait time* — it **cannot** forcibly terminate a thread stuck inside native C code (`numpy`/`scikit-learn`). While stuck, that permit remains occupied until the worker exits, and excess load is shed cleanly via `QUEUE_FULL`.
