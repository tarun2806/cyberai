# CyberAI — Phase 3.5.1 Contract Compatibility Verification

| Component | Artifact | Type | `n_features_in_` | Named Features | Status |
|---|---|---|---:|---:|---|
| Primary Scaler | `artifacts/scalers/network_scaler_2026_08_12.pkl` | `StandardScaler` | `78` | `78` | **MATCH** |
| Primary Model | `artifacts/network/network_isolation_forest_2026_08_12.pkl` | `IsolationForest` | `78` | — | **MATCH** |
| Zero-Day Scaler | `artifacts/scalers/zeroday_scaler_v2.pkl` | `StandardScaler` | `78` | `78` | **MATCH** |
| Zero-Day Model | `artifacts/network/zeroday_isolation_forest_v2.pkl` | `IsolationForest` | `78` | — | **MATCH** |

- **Validator contract:** `NETWORK_FEATURE_CONTRACT_VERSION = "cicids_prod_78_v1"` uses `scaler.feature_names_in_` directly — **0** missing names, **0** unexpected names, **0** ordering differences.
- **Both inference paths verified:** Primary and zero-day paths in `backend/app/agents/network_agent.py` call `validate_network_features()` before `scaler.transform()` and `model.decision_function()`. Legitimate numeric zeros remain accepted.
