# CyberAI — Phase 3.3 Network Production Schema Mapping & Readiness

- **Machine-Readable Mapping:** `artifacts/training_candidates/phase3_3_operational_readiness/network_schema_mapping.json`
- **Production Scaler:** `artifacts/scalers/network_scaler_2026_08_12.pkl` (`78` features)
- **Candidate Schema:** `network_cicids_77feat_contract.json` (`77` features)

## 1. Mapping Summary
| Status | Count | Details |
|---|---:|---|
| `exact_semantic_match` | **67** | Identical snake_case names (verify microsecond/byte unit parity with live extractor) |
| `renamed_equivalent` | **9** | e.g., `fwd_packets_length_total` ↔ `total_length_of_fwd_packets`, `packet_length_min` ↔ `min_packet_length`, `init_fwd_win_bytes` ↔ `init_win_bytes_forward`, `fwd_act_data_packets` ↔ `act_data_pkt_fwd`, `fwd_seg_size_min` ↔ `min_seg_size_forward` |
| `added_in_cicids77` | **1** | `protocol` (IP/L4 protocol integer) |
| `unavailable` | **2** | `destination_port`, `fwd_header_length.1` (duplicate CICIDS2017 column) |

## 2. Silent Zero-Fill Risk Identified
- **Exact location:** `backend/app/agents/network_agent.py:57`
  `ordered_feats = {k: features_dict['features'].get(k, 0) for k in expected_cols}`
- **Operational risk:** Any missing telemetry feature is **silently imputed as `0`** instead of raising a schema-validation alert or marking `FAIL_SUSPICIOUS`.
- **Recommended remediation policy (do not apply in Phase 3.3):** Enforce explicit required-feature schema checks before calling `scaler.transform()`, reject/flag payloads missing required fields, and keep the `77`-feature benchmark decoupled until live telemetry parity is validated.
