# CyberAI — Phase 3.4 Prioritized Recommendations

1. **P0 — Fail-Closed Network Telemetry Validator (Separate Engineering PR):** Replace silent zero-fill at `backend/app/agents/network_agent.py:57` with explicit schema-version & missing-feature checks.
2. **P1 — Acquire Modern Phishing URL & Email Datasets:** Collect verified scheme-present + scheme-less URLs (PhishTank, OpenPhish, URLhaus) and genuine phishing emails (Nazario) before retraining.
3. **P2 — Malware PE Benign-Heavy Shadow Replay:** Evaluate an alert-only human-review pipeline with signing/allowlist pre-filtering on ≥ `10,000` benign PE files.
4. **P3 — Keep Module Contracts Independent:** Share incident correlation and evidence storage only; never force incompatible feature vectors into one shared model input.
