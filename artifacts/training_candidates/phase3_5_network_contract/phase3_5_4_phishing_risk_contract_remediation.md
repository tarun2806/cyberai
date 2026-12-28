# CyberAI — Phase 3.5.4 Phishing Risk Contract Remediation

- **Updated:** `backend/app/agents/soc_agent.py`
- **Fix:** Derives canonical `phishing_score` strictly once from explicit `phishing_score` (if finite float in `[0.0, 1.0]`) or `max` of valid `url_threat`/`email_threat` components — never averages, never double-counts, never turns `None` into `0.0`.
- **Preserved:** `phishing_url_score` and `phishing_email_score` remain as supporting metadata only.
- **Verified:** `test_soc_canonical_phishing_score_contributes_weight_without_double_count` asserts `max(0.9, 0.1) * 0.25 = 0.225 → unified_risk_score == 22`.
