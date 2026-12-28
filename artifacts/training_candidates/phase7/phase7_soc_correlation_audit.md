# Phase 7 — SOC Correlation & Policy Audit

## Files Verified
- `backend/app/agents/soc_agent.py`
- `backend/app/agents/correlation_agent.py`
- `backend/app/core/risk_engine.py`
- `backend/app/core/policy_engine.py`

## Verified Strengths
1. **Network `invalid_input` propagation:** `SOCAgent.analyze_full_spectrum()` sets `analysis_available=False`, `risk_contribution=None`, excludes `None` from `RiskEngine` and `CorrelationAgent`, and blocks `_authorize_actions()`.
2. **Canonical phishing aggregate:** Computes `max(url_threat, email_threat)` (or explicit valid `phishing_score`) once — no double-counting.
3. **Availability-aware fusion:** `RiskEngine.calculate_risk()` excludes `None` signals and renormalizes remaining weights; returns `INSUFFICIENT_EVIDENCE` when all weights are unavailable.
4. **Correlation conflict detection:** Detects C2 beaconing + malware, multi-vector alignment, zero-day agreement, and passive high-malware / low-network conflicts.

## Verified Defects
1. **CRITICAL/HIGH — `PolicyEngine.evaluate_action()` Malware Gap (`policy_engine.py:39-45`):**
   - For malware scores `0.86–0.90` (`severity="HIGH"`), `MalwareAgent.act()` proposes `"TERMINATE_PROCESS_AND_QUARANTINE_FILE"`, which is neither in `restricted_actions` nor contains `"BLOCK"` — so `PolicyEngine` returns **`"APPROVED_BY_POLICY"`** instead of `"RECOMMEND_ACTION"`.
2. **MEDIUM — Missing `auth` / `http` Fabricated as Benign (`soc_agent.py:55-64`):**
   - When `auth` or `http` telemetry is omitted from `event_telemetry`, `SOCAgent` inserts `{"threat_score": 0.0, "status": "CLEAN"}` instead of unavailable (`None`).
3. **MEDIUM — `RiskEngine.calculate_risk()` Default Zero (`risk_engine.py:61`):**
   - Uses `scores.get(f"{key}_score", 0.0)` instead of `scores.get(f"{key}_score")` — omitted keys default to benign `0.0`.
4. **LOW — `CorrelationAgent` In-Place Mutation (`correlation_agent.py:68`):**
   - Lateral movement mutates `scores['network_score'] = max(net_score or 0.0, 0.95)` directly even if `net_score` was `None`.
