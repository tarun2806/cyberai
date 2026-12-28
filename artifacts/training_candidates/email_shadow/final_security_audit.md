# Final Security Audit — Email Shadow Scoring

## Scope Audited
- `backend/app/services/email_shadow_service.py`
- `backend/app/config/settings.py`
- `backend/app/api/phishing.py`
- `backend/tests/test_email_shadow_scoring.py`
- `artifacts/training_candidates/email_phase/reports/candidate_artifact_manifest.json`

## Hardening Applied During Audit
1. **Bounded worker pool + non-blocking API submission:** Replaced synchronous in-request execution with `ThreadPoolExecutor(max_workers=2)` + `BoundedSemaphore(max_inflight=8)`. `POST /api/phishing/analyze` now calls `submit_shadow()` (non-blocking, drops cleanly with `QUEUE_FULL` when saturated).
2. **Keyed tenant-separated HMAC-SHA256 `event_ref`:** Replaced plain SHA-256 digest with per-tenant derived HMAC-SHA256 keyed from `settings.SECRET_KEY`. Fails closed (`MISSING_HMAC_SECRET`) if secret is empty.
3. **Symlink escape & malformed manifest protection:** Rejects symlinks (`raw_path.is_symlink()`) before `resolve()`, checks `relative_to(APPROVED_CANDIDATE_ROOT)`, and fails closed on corrupt JSON (`MANIFEST_MALFORMED`).
4. **Authenticated tenant binding:** Removed raw `request.headers.get("X-Tenant-ID")` fallback from `backend/app/api/phishing.py`; uses strictly `user.get("tenant_id")` from authenticated context.

## Verdict
All high-value security, privacy, and production-isolation findings from the initial implementation are resolved and test-verified.
