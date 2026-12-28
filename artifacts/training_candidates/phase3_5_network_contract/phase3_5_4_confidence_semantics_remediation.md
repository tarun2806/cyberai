# CyberAI — Phase 3.5.4 Confidence Semantics Remediation

- **Updated:** `backend/app/agents/confidence_agent.py`
- **Changes:**
  - Filters out `None`, `bool`, non-numeric, and non-finite (`NaN`/`±inf`) values while preserving valid `0.0`.
  - `0` valid signals → `agreement: None`, `status: "INSUFFICIENT_EVIDENCE"`, `confidence_adjustment: -0.4`.
  - `1` valid signal → `agreement: None`, `status: "LIMITED_EVIDENCE"`, `confidence_adjustment: -0.25`.
  - `≥ 2` valid signals → computes `agreement` across valid active signals and penalizes missing evidence proportionally (`-0.2 * unavailable / total_expected`).
  - Always emits `evidence_coverage`, `available_signals`, and `unavailable_signals`.
