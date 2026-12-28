# Phase 8 — Network Model Validation

- **Classification:** `PASS` (Prod 78-feat contract) / `BLOCKED` (77-feat candidate schema mismatch)
- Production `network_isolation_forest_2026_08_12.pkl` (`78` features, `cicids_prod_78_v1`) validated fail-closed on both primary and zero-day paths.
- Missing model/scaler returns `threat_score=None`, `zeroday_score=None`, `confidence=None` (`FAIL_SUSPICIOUS`).
- Phase 3.2 multi-year 77-feat XGBoost (`94.68%` acc, `F1=0.865`, `AUC=0.973`) remains unpromoted due to 77↔78 schema gap (`destination_port`, `fwd_header_length.1`).
