# Privacy and Tenant Isolation

## Data Minimization
Each `EmailShadowObservation` stores **only**:
- `tenant_id` (partition key)
- `event_ref` (16-char SHA-256 pseudonymous hash, non-reversible)
- `timestamp_utc`
- `model_version`
- `production_score`, `production_label`
- `candidate_probability`, `candidate_label`
- `status`, `error_code`, `latency_ms`
- `verified_label` (optional, attached only via explicit human review)

## Strictly Excluded
- Raw email bodies
- Full email headers
- Sender/recipient email addresses
- Credentials or tokens

## Logging & Tenant Controls
- Application logs emit only a truncated SHA-256 hash of `tenant_id` and bounded error codes — never email content.
- Observations are stored in a per-tenant `deque(maxlen=EMAIL_SHADOW_MAX_RECORDS_PER_TENANT)` (default `1,000`), preventing cross-tenant reads and bounding memory growth.
