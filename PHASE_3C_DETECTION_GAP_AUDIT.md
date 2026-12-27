# PHASE 3C DETECTION GAP AUDIT

## 1. Executive Summary
Phase 3B successfully stabilized the ML baseline, but Phase 3C planning requires an architectural check. This read-only audit evaluates the current platform to prevent creating duplicate logic, identifying exactly which of the 9 requested detection types (SQLi, XSS, Ransomware, Brute Force, Port Scan, MITM, IP Spoofing, Credential Attack, Insider Threat) can be realistically implemented based on current telemetry constraints.

Currently, CyberAI possesses strong models for Network Anomaly, Zero-Day, Phishing, and Malware. However, it lacks the specific telemetry required to implement most of the requested new detection types (like Ransomware, SQLi, and Insider Threats). 

## 2. Current Detection Architecture
```text
                    AnalysisRequest (Input)
                               │
       ┌───────────────────────┼────────────────────────┐
       ▼                       ▼                        ▼
 PhishingAgent            MalwareAgent            NetworkAgent
 (url/email)            (static_features)        (features, history)
       │                       │                        │
       └───────────────────────┼────────────────────────┘
                               ▼
                        SOCAgent (Fusion)
                               │
         ┌─────────────────────┼─────────────────────┐
         ▼                     ▼                     ▼
  CorrelationAgent        RiskEngine           TemporalEngine
  (Lateral / Beacon)    (Weighted Score)     (Sequential History)
         │                     │
         └─────────────────────┼─────────────────────┐
                               ▼                     ▼
                       ExplainEngine          Response / Actions
```

## 3. Detection Matrix

| Detection         | Exists? | Complete? | Current Module | Method | Runtime Connected? | Evidence |
| ----------------- | ------- | --------- | -------------- | ------ | ------------------ | -------- |
| SQL Injection     | No      | Missing   | None           | N/A    | No                 | None     |
| XSS               | No      | Missing   | None           | N/A    | No                 | None     |
| Ransomware        | No      | Missing   | None           | N/A    | No                 | None     |
| Brute Force       | No      | Missing   | None           | N/A    | No                 | None     |
| Port Scan         | No      | Missing   | None           | N/A    | No                 | None     |
| MITM              | No      | Missing   | None           | N/A    | No                 | None     |
| IP Spoofing       | No      | Missing   | None           | N/A    | No                 | None     |
| Credential Attack | No      | Missing   | None           | N/A    | No                 | None     |
| Insider Threat    | No      | Missing   | None           | N/A    | No                 | None     |
| Zero-Day          | Yes     | Complete  | NetworkAgent   | ML     | Yes                | IsoForest / AE models in `models.yaml`, integrated via `zeroday_score` |

## 4. Telemetry Inventory

| Telemetry      | Exists? | Source | Real or Simulated? | Features Available |
| -------------- | ------- | ------ | ------------------ | ------------------ |
| Network flow   | Yes     | NetworkAgent | Simulated | Abstract `features` dict, `source_ip` |
| HTTP request   | No      | None   | N/A | None |
| URL            | Yes     | PhishingAgent | Real / Simulated | `url` string |
| Email          | Yes     | PhishingAgent | Real / Simulated | `email_text` string |
| Authentication | No      | None   | N/A | None (User Auth API exists, but not passed to inference pipeline) |
| Process        | No      | None   | N/A | Malware Agent receives `proc_id`, but no behavior/args |
| File activity  | No      | None   | N/A | None |
| DNS            | No      | None   | N/A | None |
| User activity  | Partial | AuditLog | Real | API actions logged, but not piped to SOCAgent for inference |

## 5. SQL Injection Analysis
- **Telemetry Gap:** CyberAI's `AnalysisRequest` lacks HTTP request bodies, headers, and query parameters.
- **Recommendation:** Deterministic Rules (Regex / Signatures).
- **Status:** BLOCKED BY TELEMETRY.

## 6. XSS Analysis
- **Telemetry Gap:** No HTTP payloads or browser activity telemetry available. 
- **Recommendation:** Deterministic Rules (Regex / Signatures).
- **Status:** BLOCKED BY TELEMETRY.

## 7. Ransomware Analysis
- **Telemetry Gap:** INSUFFICIENT TELEMETRY. We have no endpoint agent collecting mass file modification, entropy changes, or encryption patterns.
- **Recommendation:** Behavioral (Endpoint file write rates).
- **Status:** BLOCKED BY TELEMETRY.

## 8. Brute Force Analysis
- **Telemetry Gap:** `AnalysisRequest` does not receive authentication events (success/failure, target account). 
- **Recommendation:** Behavioral (Threshold/Rate limiting per IP/Account).
- **Status:** BLOCKED BY TELEMETRY.

## 9. Port Scan Analysis
- **Telemetry Gap:** We only have an abstract `features` dict in `NetworkEvent`. Depending on what is in `features`, we may lack `destination_port` arrays. 
- **Recommendation:** Behavioral (Unique ports per source IP in a time window).
- **Status:** DEPENDENT ON NETWORK FEATURES SCHEMA.

## 10. MITM Analysis
- **Telemetry Gap:** INSUFFICIENT TELEMETRY. No ARP, certificate, or gateway telemetry.
- **Recommendation:** Behavioral / Deterministic Rules.
- **Status:** BLOCKED BY TELEMETRY.

## 11. IP Spoofing Analysis
- **Telemetry Gap:** INSUFFICIENT TELEMETRY. No routing, MAC, or packet direction telemetry.
- **Recommendation:** Deterministic Rules.
- **Status:** BLOCKED BY TELEMETRY.

## 12. Credential Attack Analysis
- **Telemetry Gap:** INSUFFICIENT TELEMETRY. No login telemetry or account context in the inference engine.
- **Recommendation:** Behavioral (Thresholds / Distributed IP tracking).
- **Status:** BLOCKED BY TELEMETRY.

## 13. Insider Threat Analysis
- **Telemetry Gap:** INSUFFICIENT TELEMETRY. We have `AuditLog`, but it is not integrated into `SOCAgent` for live threat evaluation, and we lack resource access logs and baselines.
- **Recommendation:** ML (Anomaly Detection on User Baselines).
- **Status:** BLOCKED BY TELEMETRY.

## 14. Zero-Day Review
- **Model:** `zeroday_autoencoder` and `zeroday_isolation_forest_v2`.
- **Flow:** Extracted in `NetworkAgent` as `zeroday_score`. Fused into `SOCAgent`.
- **Duplication Risk:** Low. It shares the same input as the statistical anomaly model but isolates novel structural deviations. It correctly feeds into `RiskEngine` as a distinct `zeroday_score` component.

## 15. Rules vs Behavioral vs ML Recommendation

| Detection         | Recommended Method | Reason |
| ----------------- | ------------------ | ------ |
| SQL Injection     | RULE               | SQL syntax patterns are deterministic and static. |
| XSS               | RULE               | Script injection patterns are highly deterministic. |
| Ransomware        | BEHAVIORAL         | High velocity file writes/encryption are behavioral traits. |
| Brute Force       | BEHAVIORAL         | Counting auth failures in a time window is a simple heuristic. |
| Port Scan         | BEHAVIORAL         | Connecting to many ports in a short time is deterministic. |
| MITM              | RULE               | ARP mismatches and invalid certs are deterministic rules. |
| IP Spoofing       | RULE               | Inconsistent MAC/IP/Interface mapping is a deterministic rule. |
| Credential Attack | BEHAVIORAL         | Multi-IP targeted auth failures is a behavioral pattern. |
| Insider Threat    | ML                 | Requires learning normal user baselines to detect anomalous deviation. |
| Zero-Day          | ML                 | Requires unsupervised ML (Autoencoders) to find unknown unknowns. |

## 16. Detection Result Contract
The system currently uses `ThreatAnalysisResponse`:
- `threat_score`: 0-100 scale
- `severity`: "LOW", "MEDIUM", "HIGH", "CRITICAL"
- `status`: "CLEAN", "MALICIOUS", "FAIL_SUSPICIOUS", "DEGRADED"
- `confidence`: 0.0-1.0
- `explanation`: Contextual strings / SHAP values.

Phase 3C should reuse this exact contract for any new detection outputs.

## 17. Risk Engine Integration
The `RiskEngine` calculates a final risk score via a weighted sum of domain scores (`network`, `phishing`, `malware`, `zeroday`). 
New detectors must either:
1. Feed into existing domain agents (e.g. Port Scan feeds into `NetworkAgent`'s `threat_score`).
2. Require new config weights (e.g. `auth_score`, `endpoint_score`). 
**To avoid duplicate scoring and architectural sprawl, new deterministic detections should feed into their respective Domain Agents.**

## 18. Duplication Audit

| Duplicate/Overlap | Files | Recommendation |
| ----------------- | ----- | -------------- |
| Anomaly vs Zero-Day | `network_agent.py` | Both IsoForest and ZeroDay models evaluate Network features. Ensure weights in `RiskEngine` do not double-penalize the same anomaly. |

## 19. Test Coverage

| Detection   | Unit | Integration | Runtime | Negative | FP Test |
| ----------- | ---- | ----------- | ------- | -------- | ------- |
| SQLi        | N/A  | N/A         | N/A     | N/A      | N/A     |
| XSS         | N/A  | N/A         | N/A     | N/A      | N/A     |
| Ransomware  | N/A  | N/A         | N/A     | N/A      | N/A     |
| Brute Force | N/A  | N/A         | N/A     | N/A      | N/A     |
| Port Scan   | N/A  | N/A         | N/A     | N/A      | N/A     |
| MITM        | N/A  | N/A         | N/A     | N/A      | N/A     |
| IP Spoof    | N/A  | N/A         | N/A     | N/A      | N/A     |
| Credential  | N/A  | N/A         | N/A     | N/A      | N/A     |
| Insider     | N/A  | N/A         | N/A     | N/A      | N/A     |

## 20. Simulation vs Real Telemetry
All Phase 3C requested capabilities are **MISSING** entirely. Current platform detections (Phishing, Network, Malware) support both Simulated and Real injection via API.

## 21. Frontend Audit
The frontend dashboard currently features categories for Malware, Phishing, Network, and AI Autopilot. Introducing new categories (like Authentication/Endpoint) would require significant frontend modifications to expose new tables/graphs.

## 22. API Audit
`AnalysisRequest` in `schemas.py` handles the main inference route. To support HTTP payload, Endpoint, and Authentication detections, `AnalysisRequest` must be expanded (e.g., adding `http_event`, `auth_event`, `endpoint_event`). 

## 23. Database Audit
`ThreatEvent` (in `models.py`) is highly flexible. It stores `raw_features` and `individual_scores` as JSON, meaning new detection evidence can be safely persisted without database migrations.

## 24. Proposed Phase 3C Architecture
Instead of creating 9 new ML models and 9 new Agents, expand the existing agents into a Hybrid Intelligence Layer:

```text
                 EVENT
                   │
                   ▼
           Feature Extraction
                   │
        ┌──────────┼──────────┐
        ▼          ▼          ▼
      Rules     Behavioral     ML
        │          │          │
        └──────────┼──────────┘
                   ▼
            Evidence Layer
                   │
                   ▼
            Correlation Layer
                   │
                   ▼
              Risk Engine
                   │
                   ▼
               SOCAgent
                   │
          ┌────────┴────────┐
          ▼                 ▼
       Explain           Response
```
*Note: SQLi/XSS require a `WafAgent` (Web Application Firewall) or integration into `NetworkAgent` with deep-packet HTTP payloads.*

## 25. Prioritization

| Priority | Detection | Reason | Dependency |
| -------- | --------- | ------ | ---------- |
| P0       | Auth/Brute Force | Highest ROI for security; requires minimal schema changes. | Add `AuthEvent` schema. |
| P1       | Port Scan | Network agent exists; just needs behavioral rule implementation. | Map `NetworkEvent` ports. |
| BLOCKED  | SQLi / XSS | No HTTP telemetry exists in the pipeline. | Needs deep HTTP inspection telemetry. |
| BLOCKED  | Ransomware | No endpoint file telemetry. | Needs Endpoint Agent. |
| BLOCKED  | Insider Threat | No behavioral baselining for user resource access. | Needs massive telemetry additions. |
| BLOCKED  | MITM / IP Spoof | Lack L2/L3 routing/MAC telemetry. | Needs Deep Packet Inspection. |

## 26. Recommended Implementation Order
1. **Schema Expansion:** Expand `AnalysisRequest` to accept `AuthEvent` (login successes, failures, target user).
2. **Brute Force (Behavioral):** Implement deterministic rate-limiting detection in a new `AuthAgent`.
3. **Port Scan (Behavioral):** Add sequential port-scanning logic to `TemporalEngine` and `NetworkAgent`.
4. **Pause:** Stop and re-evaluate before building new telemetry pipelines for Ransomware or SQLi.

## 27. Final Gap Summary
```text
CURRENTLY IMPLEMENTED:
- Zero-Day (Network)
- Malware (Static)
- Phishing (URL/Email)
- Network Anomaly

PARTIALLY IMPLEMENTED:
- None of the 9 requested

SIMULATION ONLY:
- None

MISSING:
- SQLi, XSS, Ransomware, Brute Force, Port Scan, MITM, IP Spoofing, Credential Attack, Insider Threat

BLOCKED BY TELEMETRY:
- SQLi, XSS, Ransomware, MITM, IP Spoofing, Credential Attack, Insider Threat

DUPLICATE/OVERLAPPING:
- None identified in the 9 targets

REQUIRES NEW TELEMETRY:
- HTTP Requests (SQLi, XSS)
- Authentication Events (Brute Force, Credential Attacks)
- Endpoint/File Events (Ransomware)
```
