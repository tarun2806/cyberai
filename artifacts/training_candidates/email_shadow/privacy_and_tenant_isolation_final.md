# Privacy and Tenant Isolation — Final Audit

## Privacy Guarantees
- **`event_ref`:** Tenant-separated keyed **HMAC-SHA256**:
  `tenant_key = HMAC-SHA256(SECRET_KEY, "cyberai-shadow-event-ref:" + tenant_id)`
  `event_ref = HMAC-SHA256(tenant_key, explicit_ref or len:time_ns)[:16]`
- **Fail-closed secret handling:** Empty `SECRET_KEY` returns `status="unavailable"`, `error_code="MISSING_HMAC_SECRET"` — never falls back to plain SHA-256.
- **No raw content or PII:** Raw email bodies, headers, sender addresses, and credentials are never stored in `EmailShadowObservation` and never emitted in logs.
- **Exception hygiene:** `INFERENCE_EXCEPTION` logs only a truncated hash of `tenant_id`, never exception text or input content.

## Tenant Isolation Guarantees
- `backend/app/api/phishing.py` reads `tenant_id` strictly from authenticated `request.state.user.get("tenant_id")` — raw `X-Tenant-ID` header is ignored.
- Per-tenant `deque(maxlen=1000)` partitions all observations and drop counters.
- `record_human_review()` checks `obs.tenant_id == tenant_id` and returns `False` for cross-tenant references (verified by `test_tenant_isolation_cross_tenant_review_denied_and_no_pii_logged`).
- Remaining limitation: in-memory ring buffer resets on process restart.
