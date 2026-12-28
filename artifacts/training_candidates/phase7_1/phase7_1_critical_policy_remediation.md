# Phase 7.1 — Critical Policy Remediation (`BLK-7-001`)

- **Status:** **`RESOLVED`**
- **File Changed:** `backend/app/core/policy_engine.py`
- **Root Cause:** `PolicyEngine.evaluate_action()` only blocked `"BLOCK"` substring, `restricted_actions`, `CRITICAL` severity, and scores `> 90`. Malware scores `86–90` (`HIGH`) returned `("TERMINATE_PROCESS_AND_QUARANTINE_FILE", "APPROVED_BY_POLICY")`.
- **Fix:** Added `_MALWARE_CONTAINMENT_TOKENS` (`TERMINATE`, `QUARANTINE_FILE`, `DELETE_FILE`, `KILL_PROCESS`, `ISOLATE_ENDPOINT`), `is_malware_containment_action()`, expanded `restricted_actions`, and enforced an unconditional `RECOMMEND_ACTION` / `MALWARE_ALERT_ONLY_POLICY` return at the top of `evaluate_action()`.
- **Regression Tests:** `test_malware_containment_denied_at_all_scores` (20 parametrized cases: scores `50/86/90/95/100` × 4 destructive action names) + `test_non_malware_allowed_action_unaffected`.
