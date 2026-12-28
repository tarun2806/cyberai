# CyberAI — Phase 4.2 API Serialization Verification

- Verified via `test_schema_json_roundtrip_preserves_types_and_zero_score`:
  - `model_dump(mode="json")` → `json.dumps()` → `CanonicalEvidence.model_validate_json()` preserves `UUID`, timezone-aware `datetime`, `risk_score == 0.0`, and `tenant_id is None`.
- No raw file payloads, email bodies, credentials, or secrets are embedded in `CanonicalEvidence`.
