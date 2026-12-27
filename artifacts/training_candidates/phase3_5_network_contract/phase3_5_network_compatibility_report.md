# CyberAI — Phase 3.5 Network Compatibility Report

- **Production Scaler (`network_scaler_2026_08_12.pkl`):** Unchanged (`78` features, `cicids_prod_78_v1`).
- **Research `77`-Feature CICIDS Parquets:** Remain strictly decoupled (`67` exact match, `9` renamed, `1` added `protocol`, `2` unavailable: `destination_port`, `fwd_header_length.1`).
- **Gap Notes:**
  - `destination_port`: Directly available in Zeek (`id.resp_p`), Suricata (`dest_port`), and NetFlow/IPFIX (`DST_PORT`), omitted only in the cleaned no-metadata Parquets.
  - `fwd_header_length.1`: Known duplicate column emitted by CICFlowMeter v3 in CICIDS2017 CSVs (already dropped from the cleaned Parquet files, so raw duplicate verification requires original CICIDS2017 CSVs). Kept in the legacy `78`-feature contract to avoid breaking existing production artifacts.
