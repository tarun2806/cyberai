# CyberAI — Phase 3.5.1 API & Caller Integration Verification

## Concrete Integration Defects Discovered (NOT Patched — Verification Only)

When `NetworkAgent.decide()` returns fail-closed `{"status": "invalid_input", "threat_score": None, "zeroday_score": None}`:

1. **`backend/app/agents/soc_agent.py:68` & `:72`**
   - `results['network'].get('threat_score', 0)` returns **`None`** (not `0`), because the key exists with value `None`.
   - Passed directly into `correlator.correlate(...)` and `risk_engine.calculate_risk(...)`.
2. **`backend/app/agents/soc_agent.py:110`**
   - `if results['network']['threat_score'] > 0.85:` raises **`TypeError: '>' not supported between instances of 'NoneType' and 'float'`**.
   - **Minimal proposed patch:** Guard with `if results['network'].get('status') != 'invalid_input' and (results['network'].get('threat_score') or 0) > 0.85:` and short-circuit `analyze_full_spectrum()` to return `status: "invalid_input"` before risk fusion when network validation fails.
3. **`backend/app/api/network.py:57–58`**
   - `result.get('individual_scores', {}).get('network_score', 0.0) * 100` raises **`TypeError`** if `None` propagates, producing HTTP `500` (with `detail=f"Analysis failed: {str(e)}"`) instead of HTTP `422`.
   - **Minimal proposed patch:** Check `if result.get('status') == 'invalid_input': raise HTTPException(status_code=422, detail=result.get('validation_errors'))`.

## Required Regression Tests (After Patch Approval)
- `SOCAgent.analyze_full_spectrum()` with missing network feature returns `status == "invalid_input"` without `TypeError`.
- `POST /api/network/analyze` with missing/NaN/unexpected feature returns HTTP `422` structured error (no stack trace, no incident creation, no SOAR action).
