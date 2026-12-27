# CyberAI — Phase 3.5.2 Network API Error Handling

- **File updated:** `backend/app/api/network.py`
- **Before:** Missing/invalid `network_score` could hit `None * 100` → `TypeError` → HTTP `500` exposing `str(e)`.
- **After:**
  - Explicitly detects `result.get("status") == "invalid_input"` or `raw_net_score is None` before multiplication.
  - Raises HTTP **`422`** with stable structured JSON:
    ```json
    {
      "detail": {
        "status": "invalid_input",
        "error": "network_feature_contract_violation",
        "validation_errors": { ... },
        "model_version": "network_isolation_forest_2026_08_12",
        "feature_contract_version": "cicids_prod_78_v1"
      }
    }
    ```
  - Re-raises `HTTPException` unchanged and sanitizes unexpected `500` detail to `"Internal network analysis error."`.
