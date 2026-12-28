# Phase 7 — Failure-Mode & Security Audit

| Failure Mode / Scenario | Current Production Behavior | Status |
|---|---|---|
| Artifact checksum mismatch (production) | `ModelLoader` skips loading artifact when `ENVIRONMENT=production` & `VERIFY_ARTIFACTS=true` | **PASS** |
| Artifact checksum mismatch (development) | `ModelLoader` logs warning and loads anyway (`model_loader.py:124-127`) | **WARN (Acceptable in dev)** |
| Manifest integrity | All `27/27` artifacts in `artifacts_manifest.json` match SHA-256 | **PASS** |
| Network missing/invalid/NaN/Inf features | `validate_network_features()` fails closed (`status="invalid_input"`, `threat_score=None`) | **PASS** |
| Malware missing/invalid/NaN/Inf features | `validate_malware_features()` fails closed (`status="invalid_input"`, `threat_score=None`) | **PASS** |
| Malware missing model/scaler | Returns `status="DEGRADED"` with no `threat_score` (never `CLEAN`) | **PASS** |
| Network missing model/scaler | Returns `threat_score=0.5`, `zeroday_score=0.5`, `status="FAIL_SUSPICIOUS"` | **DEFECT (HIGH)** |
| Phishing URL missing feature key | `PhishingAgent.decide()` uses `.get(k, 0)` silent zero-fill | **DEFECT (MEDIUM)** |
| Phishing URL secondary fallback | `phishing_url_logistic_v2.pkl` is a `dict`, not an estimator | **DEFECT (HIGH)** |
| Malware auto-containment policy | `PolicyEngine` returns `APPROVED_BY_POLICY` for `TERMINATE_PROCESS_AND_QUARANTINE_FILE` at score `86–90` (`HIGH`) | **DEFECT (CRITICAL/HIGH)** |
| Missing `auth` / `http` telemetry | `SOCAgent` fabricates `{"threat_score": 0.0, "status": "CLEAN"}` | **DEFECT (MEDIUM)** |
| `RiskEngine` omitted key | `scores.get(f"{key}_score", 0.0)` substitutes benign `0.0` | **DEFECT (MEDIUM)** |
| Cross-tenant isolation | Preserved across API, DB, WebSocket, and correlation | **PASS** |
