# CyberAI — Phase 3.5.4 Frontend Status Handling

- **Updated:**
  - `frontend/lib/types/api.ts`: added `AnalysisStatus` union (`SECURE`, `COMPLETE`, `PARTIAL_ANALYSIS`, `INSUFFICIENT_EVIDENCE`, `FAIL_SUSPICIOUS`, `invalid_input`) and nullable `NetworkAnalyzeResponse` fields (`threat_score`, `confidence`, `is_anomaly`, optional `validation_errors`).
  - `frontend/lib/api.ts`: structured HTTP `422` handling across all 5 fetch helpers so `{detail: {status: "invalid_input", error: "network_feature_contract_violation"}}` throws a clean typed error instead of `[object Object]`.
  - `frontend/components/SeverityBadge.tsx`: added explicit `INSUFFICIENT_EVIDENCE`, `PARTIAL_ANALYSIS`, and `INVALID_INPUT` badges; changed fallback from green `LOW` to neutral `INSUFFICIENT_EVIDENCE` so unknown/unavailable states never appear green-safe.
- **Type Check:** `cd frontend && npx tsc --noEmit` → **exit `0`**.
