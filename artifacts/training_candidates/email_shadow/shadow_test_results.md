# Shadow Scoring Test Results

## Focused Suite (`backend/tests/test_email_shadow_scoring.py`)
- Disabled by default (`EMAIL_SHADOW_SCORING_ENABLED=false`)
- Valid `tfidf_logreg_w12` inference & version tracking
- Untrusted artifact path rejected (`UNTRUSTED_ARTIFACT_PATH`)
- Missing candidate artifact fails closed (`MISSING_CANDIDATE_ARTIFACT`)
- Invalid artifact SHA-256 checksum rejected (`VECTORIZER_CHECKSUM_MISMATCH`)
- Malformed / empty / non-string email input safely rejected (`INVALID_EMAIL_TEXT`)
- Missing `tenant_id` rejected (`MISSING_TENANT_ID`)
- Inference exception isolated without leaking email text (`INFERENCE_EXCEPTION`)
- Strict tenant isolation & zero raw email/PII in logs or observations
- Metrics omit `precision` / `recall` / `accuracy` without human-verified labels
- AST check confirms zero imports of `soar`, `quarantine`, `inference_engine`, or `phishing_agent`
- Timeout guard triggers `status="timeout"` (`INFERENCE_TIMEOUT_EXCEEDED`)

## Full Backend Regression
- **Initial run:** `396 passed, 4 skipped, 1 failed` (failure was docstring substring `"soar"` in test assertion — fixed to AST import inspection).
- **Artifact integrity:** `27/27` production SHA-256 checksums unchanged.
