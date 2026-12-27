# CyberAI — Phase 3.4 Network Fail-Closed Integration Proposal (NOT Applied)

- **Target File (future approved PR only):** `backend/app/agents/network_agent.py` (around line 57)
- **Current Risky Pattern:**
  ```python
  ordered_feats = {k: features_dict['features'].get(k, 0) for k in expected_cols}
  ```
  Silently substitutes `0` for any missing required feature, making dropped telemetry indistinguishable from a genuine measured zero.

## Proposed Fail-Closed Validation Helper (Proposal Only — Do NOT Edit Production Yet)

```python
REQUIRED_SCHEMA_VERSION = "cicids77_v1"

def validate_network_features(raw_features: dict, expected_cols: list[str], schema_version: str) -> tuple[bool, list[str]]:
    if schema_version != REQUIRED_SCHEMA_VERSION:
        return False, [f"SCHEMA_MISMATCH:{schema_version}!={REQUIRED_SCHEMA_VERSION}"]
    missing = [k for k in expected_cols if k not in raw_features or raw_features[k] is None]
    if missing:
        return False, missing
    return True, []
```

## Required Behavior on Validation Failure
1. Do **not** invoke `scaler.transform()` or `model.predict()`.
2. Return `status = "FAIL_CLOSED_MISSING_TELEMETRY"` with `missing_features` list and `schema_version`.
3. Emit a Prometheus metric counter (`cyberai_network_schema_reject_total`) and log structured audit context without fabricating anomaly scores.
4. Keep `77`-feature candidate completely decoupled until unit parity (`µs` vs `s`, bytes/packet) is verified with replay tests.
