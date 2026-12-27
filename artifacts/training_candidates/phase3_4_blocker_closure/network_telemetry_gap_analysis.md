# CyberAI — Phase 3.4 Network Telemetry Gap Analysis

## The Two Unavailable Features (Production `78`-Feat vs. Candidate `77`-Feat)

| Feature | Original CICIDS2017 Definition | Derivable from Zeek / Suricata / NetFlow? | Exact Semantics & Risk |
|---|---|---|---|
| **`destination_port`** | L4 TCP/UDP destination port integer (`0–65535`) of the first packet in the flow | **Yes — directly available** (`id.resp_p` in Zeek, `dest_port` in Suricata, `DST_PORT` in NetFlow/IPFIX) | Missing **only** because the cleaned no-metadata Parquets intentionally dropped `Dst Port`. Note: using `destination_port` in ML risks overfitting to specific lab ports. |
| **`fwd_header_length.1`** | **Accidental duplicate column** emitted by CICFlowMeter v3 in CICIDS2017 CSVs (identical values to `fwd_header_length`) | **Redundant alias** (`fwd_header_length`) — NOT an independent sensor measurement | Safe to eliminate when migrating to a clean `77`-feature (or `75`-feature no-TCP-window) contract; keeping it in the legacy `78`-feature scaler only preserves backward compatibility. |

## Key Engineering Finding
- Neither unavailable feature is a sensor dead-end: `fwd_header_length.1` is an upstream duplicate artifact, and `destination_port` is natively available from every flow sensor.
- The **real blocker** is the silent zero-fill in `backend/app/agents/network_agent.py:57` and the unverified unit parity (`µs` vs `s` for flow durations/IATs) between CICFlowMeter and live telemetry.
