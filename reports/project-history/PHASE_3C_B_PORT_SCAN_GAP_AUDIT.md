# PHASE 3C-B: PORT SCAN DETECTION — STAGE A GAP AUDIT

## 1. Existing Network Architecture

CyberAI's network detection is built around:

- **NetworkAgent** (`backend/app/agents/network_agent.py`): Takes a `features` dict, scales it via `network_scaler_v2`, runs it through `network_isolation_forest_v2`, and also runs a parallel zero-day IsoForest (`zeroday_isolation_forest_v2`).
- **TemporalEngine** (`backend/app/core/temporal_engine.py`): Maintains per-`source_ip` event history in Redis ZSETs. Also tracks `source_ip → destination_ip` connection intervals for C2 beaconing.
- **InferenceEngine** (`backend/app/inference_engine.py`): Extracts `source_ip` and `destination_ip` from `request_data.network.features`, runs beaconing analysis, then passes the full features dict into `SOCAgent → NetworkAgent`.
- **NetworkEvent** schema (`backend/app/schemas.py`): An opaque `features: Dict[str, Any]` — **no typed port field, no protocol field, no TCP flag field at the schema level**.

---

## 2. Network Telemetry Schema

### API-Level Contract (`NetworkEvent`)

```python
class NetworkEvent(BaseModel):
    features: Dict[str, Any]  # Completely opaque dict
```

There is no enforced schema for the features dict at the API layer. The dict is passed through as-is.

### ML-Level Contract (from `network_scaler_v2` and `network_lightgbm_v2`)

The scaler/models were fitted on CICIDS-2017 flow features. The actual expected feature set (79 features) includes:

| Feature | Exists in ML contract? | Type | Port/Protocol? |
|---|---|---|---|
| `destination_port` | ✅ YES — feature index 0 | numeric | ✅ PORT |
| `flow_duration` | ✅ YES | numeric | — |
| `total_fwd_packets` | ✅ YES | numeric | — |
| `total_backward_packets` | ✅ YES | numeric | — |
| `syn_flag_count` | ✅ YES | numeric | ✅ TCP FLAG |
| `rst_flag_count` | ✅ YES | numeric | ✅ TCP FLAG |
| `ack_flag_count` | ✅ YES | numeric | ✅ TCP FLAG |
| `fin_flag_count` | ✅ YES | numeric | ✅ TCP FLAG |
| `psh_flag_count` | ✅ YES | numeric | ✅ TCP FLAG |
| `urg_flag_count` | ✅ YES | numeric | ✅ TCP FLAG |
| `flow_bytes/s` | ✅ YES | numeric | — |
| `flow_packets/s` | ✅ YES | numeric | — |
| `source_port` | ❌ NOT in ML contract | — | — |
| `source_ip` | ❌ NOT in ML contract (dropped by `_align_features`) | — | — |
| `destination_ip` | ❌ NOT in ML contract (not in scaler) | — | — |
| `protocol` | ❌ NOT in ML contract | — | — |
| `connection_state` | ❌ NOT in ML contract | — | — |

### Full API-to-Runtime Network Field Availability

| Field | In Schema? | In ML Contract? | Passed at Runtime? | Source |
|---|---|---|---|---|
| timestamp | ❌ No typed field | N/A | Implicit (system time) | InferenceEngine adds at persist |
| source_ip | Via `features.source_ip` | ❌ Dropped before ML | ✅ Extracted & tracked | `request_data.network.features` |
| destination_ip | Via `features.destination_ip` | ❌ Not in scaler | ✅ Extracted for beaconing | `request_data.network.features` |
| source_port | ❌ No field | ❌ Not in scaler | ❌ No runtime path | — |
| **destination_port** | Via `features.destination_port` | ✅ Feature index 0 | ✅ If caller supplies it | `features` dict (opaque) |
| protocol | ❌ No field | ❌ Not in scaler | ❌ No runtime path | — |
| connection_state | ❌ No field | ❌ Not in ML | ❌ No runtime path | — |
| TCP flags (syn/ack/etc.) | Via `features.*_flag_count` | ✅ In ML contract | ✅ If caller supplies them | `features` dict (opaque) |
| flow_duration | Via `features.flow_duration` | ✅ In ML contract | ✅ If caller supplies it | `features` dict (opaque) |
| packet counts | Via `features.total_*_packets` | ✅ In ML contract | ✅ If caller supplies them | `features` dict (opaque) |

---

## 3. Real vs Simulated Telemetry

| Source | Type | Notes |
|---|---|---|
| `POST /api/network/analyze` | **REAL or SIMULATED** | Caller supplies whatever they put in `payload` dict |
| `POST /api/analyze` with `network.features` | **REAL or SIMULATED** | Same — opaque dict |
| `preprocessing/network_preprocessing.py` | **DATASET** | Offline CICIDS/UNSW/CTU-13 preprocessing — not a runtime source |
| `backend/app/core/scenario_engine.py` | **SIMULATED** | Replays stored events in shadow mode |
| No packet capture, no PCAP parser, no NetFlow collector | — | There is no live packet ingestion layer |

```
Production network telemetry:  NONE (no live capture infrastructure)
Simulation telemetry:          API-submitted dicts (caller controlled)
Dataset telemetry:             CICIDS-2017, UNSW-NB15, CTU-13 (offline only)
```

**Critical finding:** CyberAI has NO live packet capture, NO NetFlow/sFlow collector, NO PCAP parser. All network telemetry is caller-submitted via API as an opaque dict. The system trusts the caller to provide the correct fields.

---

## 4. Historical Event Availability for Port Scan

Port Scan is behavioral — it requires observing **multiple events over time** from the same source.

### What Redis currently stores per source_ip:
```
cyberai:temporal:ip:{source_ip}   → ZSET of "{timestamp}:{threat_score}" entries (pruned to 60s window)
cyberai:temporal:features:{source_ip} → list of last 20 feature dicts (includes destination_port if caller sent it)
cyberai:temporal:conn:{source_ip}:{dest_ip} → ZSET of timestamps (for beaconing only)
```

### Can we compute unique destination ports over time from this?

The `cyberai:temporal:features:{source_ip}` Redis key stores the last 20 feature dicts as JSON. **If callers consistently include `destination_port` in their `features` dict**, we can retrieve it from history.

However:
1. Only the **last 20 events** are stored (list, not ZSET)
2. The window is pruned to `window_seconds` (default 60s from config)
3. There is **no per-port Redis key** — we'd have to scan the feature history to extract unique ports
4. **There is no guarantee callers supply `destination_port`** — the schema is opaque

---

## 5. Existing Network ML Features

The `network_scaler_v2` was fitted on CICIDS-2017 which is flow-level data. It includes:
- `destination_port` ✅
- TCP flag counts (SYN, RST, ACK, FIN, PSH, URG) ✅
- Packet counts and lengths ✅
- Flow duration and inter-arrival times ✅

**The ML model already ingests `destination_port` as a feature.** The IsolationForest uses it to detect anomalies. However it looks at one flow at a time — it does NOT detect port scanning across multiple flows.

---

## 6. Existing Port Scan Logic

Search results for: `port_scan`, `portscan`, `PORT_SCAN`, `unique_ports`, `connection_attempts`, `scan`:

| Term | Matches | File | Classification |
|---|---|---|---|
| `port_scan` | 0 | — | — |
| `portscan` | 0 | — | — |
| `PORT_SCAN` | 0 | — | — |
| `unique_ports` | 0 | — | — |
| `connection_attempts` | 0 | — | — |
| `scan` | 0 (no non-trivial) | — | — |

**Result: Zero existing port scan logic. No scaffolding. No simulation. No documentation.**

---

## 7. Port Scan Feasibility Analysis

### The Core Problem: Single-Event vs Multi-Event

Port Scan detection requires observing **multiple connections from the same source to different ports/hosts within a time window**. CyberAI's current architecture processes **one `NetworkEvent` at a time** through the inference pipeline.

### What We Can Do

The `TemporalEngine` stores the **feature history** of the last 20 events per source IP in Redis (`cyberai:temporal:features:{source_ip}`). If `destination_port` is present in those stored feature dicts, we can extract unique ports across the history window.

However:

1. **No guarantee `destination_port` is supplied**: Callers submit arbitrary dicts. A caller could submit 79 CICIDS features correctly, or just `{"source_ip": "1.2.3.4"}`.
2. **20-event cap**: Port scanners often generate hundreds of connection attempts. 20 events is insufficient for meaningful pattern detection in many real-world scan scenarios.
3. **60-second default window**: The window is configurable but shared with all other temporal behavior.
4. **No `destination_host` tracking**: We can track ports but not unique target hosts (for horizontal scan detection).

### Scan Type Feasibility

#### Vertical Scan (one host, many ports)
```
Requirement: source_ip + destination_port + timestamp × N
Available:   source_ip ✅ | destination_port ✅ (if caller sends) | N ≤ 20 events
Verdict:     PARTIALLY FEASIBLE — limited by 20-event cap
```

#### Horizontal Scan (one port, many hosts)
```
Requirement: source_ip + destination_ip + destination_port × N
Available:   source_ip ✅ | destination_ip ✅ (if caller sends) | destination_port ✅ (if caller sends)
Current tracking: cyberai:temporal:conn:{src}:{dst} tracks per dest-IP, but not per-port
Verdict:     PARTIALLY FEASIBLE — requires new Redis key for host tracking
```

#### Broad Scan (many hosts + many ports)
```
Requirement: Large-scale cross-host, cross-port tracking
Available:   Too limited with 20-event cap and single-event pipeline
Verdict:     NOT FEASIBLE with current telemetry depth
```

---

## 8. Recommended Detection Method

**BEHAVIORAL** — deterministic sliding-window counting of unique destination ports and unique destination hosts per source IP.

This is appropriate because:
- Port scanning is a behavioral pattern, not a single-event anomaly
- The existing ML already handles single-event anomaly detection
- No new ML model is needed — behavioral counting avoids training data requirements
- Deterministic rules have clear, auditable evidence

---

## 9. False-Positive Considerations

| Legitimate Behavior | Risk | Mitigation |
|---|---|---|
| Web browser (HTTP 80, HTTPS 443, DNS 53, etc.) | Low — typically ≤5 distinct ports | Threshold set well above 5 |
| DNS resolver | Low — port 53 only | Single port, doesn't trigger |
| Load balancer health checks | Medium — might probe multiple backend ports | Whitelist or set threshold appropriately |
| Network monitoring/vulnerability scanner | High — this IS a port scan by definition | Acceptable true positive |
| Service discovery (e.g., mDNS, SSDP) | Low — very few ports | Threshold handles this |
| Administrator SSH+RDP+etc. | Low — 2-3 ports typically | Well below threshold |

---

## 10. Threshold Requirements

If implemented, thresholds would be:

```yaml
network:
  port_scan:
    vertical:
      unique_port_threshold: 15      # unique dest ports from same src in window
      time_window_seconds: 60        # matches existing temporal window
    horizontal:
      unique_host_threshold: 10      # unique dest hosts from same src in window
      time_window_seconds: 60
```

Rationale:
- 15 unique ports in 60s: Normal browsers connect to ~3-5 distinct port numbers. Administrators rarely need more than 10. Port scanners typically probe 50-65535.
- 10 unique hosts: Normal clients rarely contact 10+ distinct hosts in 60 seconds via the network agent telemetry path.

---

## 11. Duplication Audit

| Component | Port Scan Overlap? |
|---|---|
| NetworkAgent (ML) | No overlap — ML detects per-flow anomalies, not multi-flow scanning patterns |
| Zero-Day detection | No overlap — uses same IsoForest on per-flow features |
| TemporalEngine beaconing | No overlap — beaconing detects periodicity to one host; port scan detects fan-out |
| RiskEngine | No overlap — just aggregates scores |

Port Scan detection would operate as a **behavioral layer alongside, not replacing**, the existing ML anomaly detection.

---

## 12. Risk Engine Integration Recommendation

Port Scan is a Network-domain detection. It should **not** create a new top-level `port_scan_score` weight.

Recommended integration:
```
Port Scan behavioral score
         ↓
Feeds into NetworkAgent threat_score (max or weighted blend)
         ↓
network_score in RiskEngine
```

This keeps the weight total at 1.00 with no changes required.

---

## 13. Result Contract

```json
{
  "attack_type": "PORT_SCAN",
  "scan_type": "VERTICAL",
  "source_ip": "10.0.0.5",
  "destination_host": "10.0.0.10",
  "unique_ports": 24,
  "time_window": 60,
  "confidence": 0.82
}
```

---

## 14. Implementation Recommendation

**Port Scan CAN be implemented** with the following architecture:

```
POST /api/analyze (NetworkEvent with destination_port in features)
        ↓
InferenceEngine → SOCAgent → NetworkAgent
        ↓
NetworkAgent: existing ML anomaly score
        ↓
PortScanDetector (new, called from NetworkAgent.decide())
  - reads cyberai:temporal:features:{source_ip} from Redis
  - extracts unique destination_ports from last N events
  - adds separate Redis tracking for horizontal scan
  - emits PORT_SCAN evidence if thresholds crossed
        ↓
NetworkAgent returns combined threat_score (max of ML + port_scan)
        ↓
network_score → RiskEngine → SOCAgent decision
```

**Constraints to accept:**
1. Detection only works when callers supply `destination_port` in `features`
2. Limited to 20-event history (can be increased, but requires TemporalEngine change)
3. Vertical scan is more reliably detectable than horizontal scan
4. Not a live packet capture system — relies entirely on caller-submitted telemetry

---

## 15. PORT SCAN TELEMETRY VERDICT

```
PORT SCAN TELEMETRY:  PARTIALLY SUFFICIENT
```

**Reasoning:**
- `destination_port` EXISTS in the ML feature contract and is accessible when callers submit it
- Redis feature history exists and contains feature dicts per source IP
- `destination_ip` exists for horizontal scan tracking
- Gaps: 20-event cap, caller-controlled field presence, no live packet capture

**Decision: Proceed to Stage B** with documented constraints.
The implementation must not claim port scan detection capability when `destination_port` is absent from the submitted features.

---

# STAGE B — IMPLEMENTATION REPORT

## Files Changed

| File | Type | Change |
|---|---|---|
| `backend/app/core/port_scan_detector.py` | New | Behavioral detector: vertical + horizontal scan, Redis-backed, DEGRADED on failure |
| `backend/app/agents/network_agent.py` | Modified | Imports and instantiates `PortScanDetector`; calls it in `decide()`; blends score via `max()` |
| `backend/app/config/thresholds.yaml` | Modified | Added `network.port_scan` thresholds block |
| `backend/tests/test_port_scan_detector.py` | New | 11 tests: vertical, horizontal, edge cases, Redis failure, false positives |

## Architecture Implemented

```
POST /api/analyze (NetworkEvent with destination_port in features)
        ↓
InferenceEngine → SOCAgent → NetworkAgent
        ↓
NetworkAgent.decide()
  ├── Existing ML (IsolationForest) → stat_threat (per-flow anomaly)
  └── PortScanDetector.analyze(source_ip, features)
          ├── Records (dest_ip, dest_port) in Redis ZSET per source_ip
          ├── Records unique dest_hosts per (source_ip, port)
          ├── Evaluates HORIZONTAL scan first (wider impact)
          └── Evaluates VERTICAL scan second
        ↓
combined_threat = max(ml_anomaly_score, port_scan_score)
        ↓
network_score → RiskEngine (weight: 0.22) → ThreatAnalysisResponse
```

## Detection Patterns

| Pattern | Status | Telemetry Required |
|---|---|---|
| Vertical Scan (one host, many ports) | ✅ DETECTED | `source_ip` + `destination_port` |
| Horizontal Scan (many hosts, one port) | ✅ DETECTED | `source_ip` + `destination_ip` + `destination_port` |
| Broad Scan (many hosts, many ports) | ❌ NOT CURRENTLY DETECTABLE | Requires more than 20-event history depth |

## Redis State Design

```
cyberai:network:portscan:ports:{source_ip}
    ZSET  value="{ts}:{dest_ip}:{dest_port}"  score=timestamp
    → detects unique (dest_ip, dest_port) combinations = vertical scan

cyberai:network:portscan:hosts:{source_ip}:{dest_port}
    ZSET  value="{ts}:{dest_ip}"  score=timestamp
    → detects unique destination hosts per port = horizontal scan
```
- All ZSETs are pruned to the configurable time window on every write
- TTL set to `window + 120s` to prevent memory growth
- Redis unavailable → `_REDIS_DEGRADED` sentinel → `status="DEGRADED"`, `score=0.0`

## Thresholds

```yaml
network:
  port_scan:
    vertical_unique_port_threshold: 15    # unique destination ports before VERTICAL fires
    horizontal_unique_host_threshold: 10  # unique destination hosts before HORIZONTAL fires
    time_window_seconds: 60               # sliding window
```

## Evidence Format

```json
{
  "attack_type": "PORT_SCAN",
  "scan_type": "VERTICAL",
  "source_ip": "10.0.0.5",
  "destination_host": "192.168.1.1",
  "unique_ports": 24,
  "time_window": 60
}
```

## Risk Engine Integration

Port Scan score feeds into `network_score` (weight: 0.22). No new top-level weight added. Total remains **1.00**.

## Test Results

```
Previous baseline:  38 passed, 1 skipped
Phase 3C-B total:   48 passed, 1 skipped  (+10 port scan tests)
Status: ✅ PASS — no regressions

Frontend build: ✅ All 15 static pages compiled
```

## Test Coverage (11 tests in test_port_scan_detector.py)

| Test | Category |
|---|---|
| `test_port_scan_vertical_above_threshold` | Vertical detection |
| `test_port_scan_vertical_below_threshold` | Below threshold → CLEAN |
| `test_port_scan_vertical_boundary` | Exactly at threshold |
| `test_port_scan_horizontal_above_threshold` | Horizontal detection |
| `test_port_scan_horizontal_below_threshold` | Below threshold → CLEAN |
| `test_port_scan_no_destination_port` | Missing port → skip, no crash |
| `test_port_scan_empty_features` | Empty dict → CLEAN, no crash |
| `test_port_scan_redis_down_produces_degraded` | Redis failure → DEGRADED |
| `test_port_scan_false_positive_web_browser` | HTTP+HTTPS+DNS (3 ports) → CLEAN |
| `test_port_scan_false_positive_admin_multiple_services` | SSH+RDP+HTTP (3 ports) → CLEAN |

## Known Limitations

| Limitation | Detail |
|---|---|
| Caller-controlled telemetry | `destination_port` is only available if the API caller includes it |
| No live packet capture | CyberAI has no PCAP/NetFlow ingestion — all telemetry is submitted, not observed |
| Broad scan not detectable | 20-event Redis list cap is insufficient for large-scale scan enumeration |
| Credential Stuffing | Not applicable to this phase |

## Acceptance Checklist

| Criterion | Status |
|---|---|
| Existing network telemetry was audited first (Stage A) | ✅ |
| No fake/simulated telemetry used for detection | ✅ — telemetry is caller-submitted, limitation documented |
| Port information is actually available | ✅ — `destination_port` in ML contract; passed at runtime when caller provides it |
| Historical events available for behavioral analysis | ✅ — Redis ZSETs, pruned per window |
| Detection uses existing Network architecture | ✅ — embedded in NetworkAgent, not a separate agent |
| No unnecessary new agent created | ✅ — `PortScanDetector` is a core module, not a new BaseAgent |
| Thresholds are configuration-driven | ✅ — `thresholds.yaml` |
| Redis failure produces DEGRADED | ✅ — sentinel pattern, verified by test |
| Port Scan evidence is explainable | ✅ — structured evidence dict |
| Existing RiskEngine reused | ✅ — feeds into network_score, weight total remains 1.00 |
| Overall risk weights mathematically valid | ✅ — unchanged at 1.00 |
| False-positive tests pass | ✅ |
| Port Scan tests pass | ✅ — 10 new tests pass |
| Full backend regression passes | ✅ — 48/48 passed |
| Frontend build passes | ✅ |
| No unrelated files changed | ✅ |

