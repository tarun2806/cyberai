# CyberAI — Phase 4.1 Detection Module Integration Audit

| Module | File | Model & Contract | Missing/Invalid Input Behavior | Gap |
|---|---|---|---|---|
| **Network** | `backend/app/agents/network_agent.py` | `network_isolation_forest_2026_08_12` (`78`-feat) + `zeroday_isolation_forest_v2` (`78`-feat) | **Fail-closed:** `status="invalid_input"`, `threat_score=None`, HTTP `422` | `77`-feat research candidates remain decoupled |
| **Phishing** | `backend/app/agents/phishing_agent.py` | `phishing_url_xgboost_v2` (`8`-feat) + `phishing_email_logistic_v2` (TF-IDF `5000`) | **Gap:** defaults `url_threat=0.0, email_threat=0.0, status="CLEAN"` even when input is omitted; fallback `0.5` if model missing | Needs explicit `not_evaluated` / `invalid_input` status; email model is spam baseline |
| **Malware** | `backend/app/agents/malware_agent.py` | `malware_lightgbm_2026_08` (`2,381`-dim EMBER-2018 PE) | **Gap:** line `36` silently zero-fills missing features (`data['static_features'].get(k, 0)`); empty input returns `threat_score=0.0, status="CLEAN"` | Needs Phase 3.5-style fail-closed validator + PE-only parser gate |
