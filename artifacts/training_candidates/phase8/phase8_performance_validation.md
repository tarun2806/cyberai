# Phase 8 — Performance Validation

- **Classification:** `PASS`
- **4-Model + Scaler Cold Load Total:** `4,881.0 ms` (`4.88 s`)

| Production Model | Avg Inference Latency (`20` runs) |
|---|---:|
| `phishing_url_xgboost_v2` | `3.98 ms` |
| `phishing_email_logistic_v2` | `1.63 ms` |
| `malware_lightgbm_2026_08` | `43.27 ms` |
| `network_isolation_forest_2026_08_12` | `24.08 ms` |

- Note: `malware_lightgbm_2026_08` emits sklearn `UserWarning: X does not have valid feature names` when passed the NumPy array output of `StandardScaler.transform()`.
