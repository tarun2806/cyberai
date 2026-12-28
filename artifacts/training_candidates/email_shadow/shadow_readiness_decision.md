# Shadow Readiness Decision

## Final Decision
**`SHADOW_READY_WITH_LIMITATIONS`**

## Rationale
The isolated shadow-scoring capability for `tfidf_logreg_w12` is safe to enable in observational mode (`EMAIL_SHADOW_SCORING_ENABLED=true`):
- Default disabled (`false`).
- Explicit allowlisted path + SHA-256 verification against `candidate_artifact_manifest.json`.
- Zero raw email body/header/PII storage or logging.
- Tenant-isolated bounded observation ring buffer and honest metrics contract (no fabricated accuracy without human-verified labels).
- Zero impact on production verdicts, severity, SOAR actions, or API response contracts.
- Production `phishing_email_logistic_v2.pkl` and all `27/27` manifest entries remain unchanged.

## Documented Limitations
1. Observations are currently held in-memory per tenant (`deque(maxlen=1000)`); persistent cross-restart storage should be added only after shadow evaluation proves useful.
2. Timeout checking is post-call wall-clock budgeting rather than async/worker preemption.
3. No real-world `2023–2026` paired corporate/personal email benchmark exists yet; live shadow traffic with human review is the intended path to collect that evidence safely.

## Operational Runbook
- **Enable:** `EMAIL_SHADOW_SCORING_ENABLED=true` → restart backend.
- **Monitor:** call `get_email_shadow_service().get_tenant_metrics(tenant_id)`.
- **Disable / Rollback:** `EMAIL_SHADOW_SCORING_ENABLED=false` (or unset) → restart backend.
