# CyberAI — Phase 4.2 Module Adapter Implementation

- `adapt_network_evidence()` (`backend/app/core/canonical_evidence.py`): preserves `zeroday_score`, `port_scan`, `validation_errors`, `model_version`, `feature_contract_version`, and `source_ip` (`entity_type="ip"`).
- `adapt_malware_evidence()`: preserves `process_id` (`entity_type="process"`), `validation_errors`, and `model_name="malware_lightgbm_2026_08"` when `COMPLETE`.
- `adapt_phishing_evidence()`: preserves `url_threat` and `email_threat` in `indicators`; computes `risk_score = max(valid_components)` without inventing `0.0` for omitted channels or fabricating confidence.
