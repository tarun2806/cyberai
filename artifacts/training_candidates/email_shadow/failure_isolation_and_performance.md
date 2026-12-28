# Failure Isolation and Performance

## Controls Implemented
1. **Default disabled:** zero overhead when `EMAIL_SHADOW_SCORING_ENABLED=false`.
2. **Thread-safe lazy loading:** candidate artifacts load once on first enabled call under a lock.
3. **Bounded inference timeout:** `EMAIL_SHADOW_TIMEOUT_MS` (default `250.0 ms`); calls exceeding budget return `status="timeout"`, `error_code="INFERENCE_TIMEOUT_EXCEEDED"`, `probability=None`.
4. **Exception isolation:** both `EmailShadowScoringService.score()` and the API hook catch exceptions and return structured errors without interrupting production responses.
5. **Bounded memory:** per-tenant `deque(maxlen=1000)` prevents unbounded growth.

## Known Limitation
Timeout enforcement is currently post-call wall-clock budgeting (synchronous in-process). For high-throughput production deployments, execute shadow scoring on a bounded background queue/worker thread pool so even a slow pathological input cannot add latency to the request thread.
