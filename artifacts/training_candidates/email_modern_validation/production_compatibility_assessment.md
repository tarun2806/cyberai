# Production Integration & Compatibility Audit

## Inspected Production Components
- `backend/app/agents/phishing_agent.py`:
  - Loads `phishing_email_tfidf_v2` + `phishing_email_v2` (`phishing_email_logistic_v2.pkl`).
  - Calls `tfidf.transform([features['email_text'].lower()])` and `float(model.predict_proba(vect)[0][1])`.
  - Fail-closed behavior verified (`status="invalid_input"`, `email_threat=None` on missing/empty/malformed input).
- `backend/app/inference_engine.py`:
  - **Minor inconsistency noted (line 321):** XAI branch calls `tfidf.transform([request_data.phishing.email_text])` without explicit `.lower()` (benign while `TfidfVectorizer(lowercase=True)` is used, but should be standardized during any future swap).
  - **Minor default noted (line 264):** `results['phishing'].get('email_threat', 0)` falls back to `0` if the key is missing.
- `backend/app/api/phishing.py`:
  - **Minor default noted (line 106):** `.get('phishing_email_score', 0.0) * 100` falls back to `0.0` if missing.
- `backend/app/core/canonical_evidence.py`:
  - `adapt_phishing_evidence()` cleanly normalizes `url_threat` and `email_threat` to `[0.0, 1.0]` while preserving `None` and `INVALID_INPUT` / `FAIL_SUSPICIOUS`.

## Required Changes for a Future Controlled Replacement (Not Applied)
1. Register new candidate `.pkl` vectorizer + model under `artifacts/phishing/` and `artifacts/scalers/` with SHA-256 entries in `artifacts/artifacts_manifest.json`.
2. Update `config/models.yaml` email `primary` key (keeping `phishing_email_logistic_v2` as fallback/rollback).
3. Run shadow scoring alongside production v2 before switching decisions.
4. Standardize `.lower()` in `inference_engine.py:321` and remove `0`/`0.0` fallback defaults in `inference_engine.py:264` and `api/phishing.py:106`.

## Rollback Plan
Revert `config/models.yaml` `primary` key back to `phishing_email_v2` (`phishing_email_logistic_v2.pkl`), which remains untouched with verified SHA-256 checksum.

## Explanation of Previous `pytest` Exit Code 4
The earlier invocation passed a non-existent path:
`pytest backend/tests/test_email_candidate_pipeline.py backend/tests/test_phishing_agent.py`
Pytest exits with **code 4** (`UsageError: file or directory not found: backend/tests/test_phishing_agent.py`) when a CLI test path does not exist. Re-running `test_email_candidate_pipeline.py` alone exited `0` (`9 passed`).
