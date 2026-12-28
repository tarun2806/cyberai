# CyberAI — Phase 4.1 Canonical Evidence Contract Proposal

*(Proposed only — not yet implemented.)*

```json
{
  "evidence_id": "uuid-v4",
  "tenant_id": "org-or-personal-id",
  "source_module": "network | phishing_url | phishing_email | malware_pe | auth | http",
  "source_type": "detection | observation | threat_intel | model_prediction | analyst_conclusion",
  "observed_at": "ISO-8601 UTC | null",
  "ingested_at": "ISO-8601 UTC",
  "entity_type": "url | domain | email | ip | host | file_sha256 | user",
  "entity_value": "normalized or privacy-safe hash/reference",
  "verdict": "malicious | suspicious | benign | unknown | not_applicable",
  "severity": "CRITICAL | HIGH | MEDIUM | LOW | INFORMATIONAL | INSUFFICIENT_EVIDENCE",
  "confidence": "float [0..1] | null",
  "risk_score": "float [0..1] | null",
  "analysis_status": "COMPLETE | PARTIAL_ANALYSIS | INSUFFICIENT_EVIDENCE | INVALID_INPUT | DEGRADED",
  "model_name": "string | null",
  "model_version": "string | null",
  "feature_contract_version": "string | null",
  "indicators": [],
  "explanation": {},
  "raw_reference": "uri | null",
  "provenance": {}
}
```

- Nullable fields (`confidence`, `risk_score`, `observed_at`, `model_version`) explicitly distinguish unavailable/invalid evidence from `0.0` / benign.
- Separates raw detections, TI matches, model predictions, and analyst conclusions by `source_type`.
