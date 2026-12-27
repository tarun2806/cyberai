# CyberAI — Phase 3.4 Network Complete Feature Contract (77 vs. 78)

- **Production Scaler:** `artifacts/scalers/network_scaler_2026_08_12.pkl` (`78` features)
- **Candidate Contract:** `data/dataset_registry/feature_contracts/network_cicids_77feat_contract.json` (`77` features)
- **Machine-Readable Mapping:** `artifacts/training_candidates/phase3_3_operational_readiness/network_schema_mapping.json`

## Summary of All 77 Candidate Features + 2 Unavailable Production Features

| Classification | Count | Features | Missing-Value Policy |
|---|---:|---|---|
| **Directly available (`exact_semantic_match`)** | **67** | Flow duration, pkt/byte counts, IAT stats, TCP flag counts, header lengths, bulk/subflow/active/idle stats | **Reject payload (fail-closed)** — never zero-fill |
| **Reliably derivable / renamed (`renamed_equivalent`)** | **9** | `fwd_packets_length_total`, `bwd_packets_length_total`, `packet_length_min`, `packet_length_max`, `avg_packet_size`, `init_fwd_win_bytes`, `init_bwd_win_bytes`, `fwd_act_data_packets`, `fwd_seg_size_min` | Explicit alias map + unit verification (`bytes`, `µs`) |
| **Requires L4 header (`added_in_cicids77`)** | **1** | `protocol` (IANA IP protocol int: `6=TCP`, `17=UDP`, `1=ICMP`) | Reject if missing |
| **Unavailable in Parquet (`unavailable` in 77-feat)** | **2** | `destination_port`, `fwd_header_length.1` | See `network_telemetry_gap_analysis.md` |

## Constant (Zero-Variance) Features in CICIDS2017 Train (`8`)
`Bwd PSH Flags`, `Bwd URG Flags`, `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate`.
*(Preserved in the 77-feature contract; may be dropped in a future slim contract after live parity confirmation.)*
