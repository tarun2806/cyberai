# Phase 9 — Phishing URL Validation
- **Classification:** `PASS` (Parity & fallback) / `BLOCKED` (Scheme-less external shift)
- Binary `0/1` feature parity verified across `PhishingAgent` and `InferenceEngine`; dict fallback `phishing_url_logistic_v2.pkl` unwrapped cleanly (`entropy` index `3` vs. `7`).
