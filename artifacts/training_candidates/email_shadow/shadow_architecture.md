# Email Shadow Scoring Architecture

## Design Overview
`EmailShadowScoringService` (`backend/app/services/email_shadow_service.py`) runs the research candidate `tfidf_logreg_w12` (`20,000`-token TF-IDF + Logistic Regression) strictly in **observational shadow mode**.

## Strict Isolation Boundaries
- **Default disabled:** `EMAIL_SHADOW_SCORING_ENABLED=false` in `backend/app/config/settings.py`.
- **Sole decision authority:** `phishing_email_logistic_v2.pkl` (`PhishingAgent` → `InferenceEngine` → `SOCAgent`).
- **Non-authoritative hook:** `backend/app/api/phishing.py` invokes `shadow_svc.score(...)` inside a `try/except` block *after* production scoring and *never* feeds its output into `email_score`, `verdict`, `state`, risk fusion, SOAR actions, or the HTTP response body.
- **No WebSocket publishing:** Shadow results are never broadcast to live WebSocket rooms.

## Enable / Disable / Rollback
- **Enable:** set `EMAIL_SHADOW_SCORING_ENABLED=true` in the backend environment and restart the API process.
- **Disable / Rollback:** set `EMAIL_SHADOW_SCORING_ENABLED=false` (or unset it) and restart. Zero schema migrations or production artifact changes are required.
