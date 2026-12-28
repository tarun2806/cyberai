# Phase 7 — Canonical Evidence Integration Audit

- **Schema:** `backend/app/core/canonical_evidence.py` (`CanonicalEvidence`, Pydantic v2, `schema_version="1.0"`, `extra="forbid"`)
- **Validation:** Timezone-aware timestamps (`observed_at`, `ingested_at`), `[0.0, 1.0]` finite non-boolean score validation (`normalize_unit_score`), explicit `AnalysisStatus` enum (`COMPLETE`, `PARTIAL_ANALYSIS`, `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, `DEGRADED`, `UNSUPPORTED`, `FAIL_SUSPICIOUS`).

## Field Coverage Matrix

| Required Provenance Field | Present in `CanonicalEvidence`? | Populated by Adapters? |
|---|---|---|
| `evidence_id` (UUID) | Yes | Yes (auto-UUID) |
| `tenant_id` | Yes (`Optional[str]`) | **No** (`SOCAgent` does not populate `tenant_id`) |
| `source_module` | Yes | Yes (`network`, `malware`, `phishing`) — **`auth` and `http` omitted** |
| `source_type` | Yes (`"model_prediction"`) | Defaulted |
| `observed_at` / `ingested_at` | Yes (tz-aware UTC) | Yes |
| `entity_type` / `entity_reference` | Yes | Network (`ip`), Malware (`process`), **Phishing (`None`)** |
| `verdict` / `severity` | Yes | Yes (with `None` for invalid/degraded) |
| `confidence` / `risk_score` | Yes (`[0.0, 1.0]`) | Yes |
| `model_name` | Yes | Malware only (hardcoded `"malware_lightgbm_2026_08"`); **missing for Network & Phishing** |
| `model_version` | Yes | Network & Phishing (`"v2"`), **missing for Malware** |
| `feature_contract_version` | Yes | Network only; **missing for Malware & Phishing** |
| **Model artifact SHA-256** | **No** (would go in `provenance`) | **No** |
| **Decision threshold** | **No** (would go in `provenance`) | **No** |
| **Dedicated DB Persistence** | **No** | `ThreatEvent` only stores `model_versions_used` JSON, not canonical evidence records |
