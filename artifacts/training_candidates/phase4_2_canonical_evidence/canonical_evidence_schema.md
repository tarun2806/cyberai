# CyberAI — Phase 4.2 Canonical Evidence Schema

- **Implementation:** `backend/app/core/canonical_evidence.py` (`EVIDENCE_SCHEMA_VERSION = "1.0"`, Pydantic v2, `extra="forbid"`)
- **Identity & Time:** UUID v4 `evidence_id`; timezone-aware `observed_at` and `ingested_at` (naive datetimes rejected).
- **Score Normalization:** `normalize_unit_score()` validates `[0.0, 1.0]`, rejects `bool`, non-numeric, `NaN`, and `±inf`, preserves valid `0.0` and `None`.
- **Statuses:** `COMPLETE`, `PARTIAL_ANALYSIS`, `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, `DEGRADED`, `UNSUPPORTED`, `FAIL_SUSPICIOUS`.
- **Separation:** `verdict`, `severity`, `confidence`, `risk_score`, and `analysis_status` are distinct fields; `tenant_id` is `Optional[str] = None` (never defaulted to a synthetic tenant).
