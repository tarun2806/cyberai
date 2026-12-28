# Production Decision Independence

## Verified Independence
- `EmailShadowScoringService` has zero imports from `soar`, `quarantine`, `inference_engine`, or `phishing_agent` (verified by AST test).
- `phishing_email_logistic_v2.pkl` remains the sole production authority for `email_score`, verdict, severity, incident correlation, SOAR actions, and audit records.
- `POST /api/phishing/analyze` executes `submit_shadow()` inside a `try/except` **after** production scoring and discards its return value; response schema is unchanged.
- Tested failure modes: disabled mode, enabled mode, invalid input, missing tenant, missing artifact, untrusted/symlink path, invalid checksum, malformed manifest, missing HMAC secret, inference exception, timeout, queue saturation (`QUEUE_FULL`), and post-shutdown submission.
