# CyberAI — Phase 3.5.3 Status Propagation Audit

| Layer | File | `invalid_input` / `PARTIAL_ANALYSIS` / `INSUFFICIENT_EVIDENCE` Handling | Status |
|---|---|---|---|
| **NetworkAgent** | `backend/app/agents/network_agent.py` | Emits `status: "invalid_input"`, `threat_score: None`, `zeroday_score: None` | **PASS** |
| **Network API** | `backend/app/api/network.py` | Maps `invalid_input` / `None` to HTTP **`422`** structured detail (no stack trace) | **PASS** |
| **RiskEngine** | `backend/app/core/risk_engine.py` | Emits `INSUFFICIENT_EVIDENCE`, `available_signals`, `unavailable_signals` | **PASS** |
| **SOCAgent** | `backend/app/agents/soc_agent.py` | Emits `PARTIAL_ANALYSIS` / `INSUFFICIENT_EVIDENCE`, `network_analysis_available: False` | **PASS** *(see phishing key defect)* |
| **ConfidenceAgent** | `backend/app/agents/confidence_agent.py` | Filters `None` (no crash), **but** inflates `agreement = 1.0` on missing/single signal | **REMEDIATION REQUIRED** |
| **Frontend UI** | `frontend/src/` | `0` handlers for `invalid_input`, `PARTIAL_ANALYSIS`, `INSUFFICIENT_EVIDENCE`, or HTTP `422` | **REMEDIATION REQUIRED** |
