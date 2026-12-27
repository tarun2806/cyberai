# CYBERAI — PHASE 3C-C TELEMETRY EXPANSION AUDIT

## 1. PURPOSE

Phase 3C-B successfully implemented Port Scan Detection using the existing `NetworkEvent` telemetry pipeline. The audit established that CyberAI does not currently perform live packet capture; telemetry is caller-submitted via the `/api/analyze` and `/api/network/analyze` endpoints.

As we look toward remaining Phase 3C detection capabilities (SQL Injection, XSS, Ransomware, MITM, IP Spoofing, Insider Threat), we must evaluate the required telemetry before implementing the detectors. **We must not build detectors for telemetry that the system does not receive.**

This audit determines which telemetry pipeline offers the highest security value with the lowest architectural complexity to guide the next development phase.

---

## 2. TELEMETRY PIPELINE ANALYSIS

### Priority 1: HTTP Request Telemetry (Highest Value, Lowest Complexity)

**Unlocks:** SQL Injection (SQLi), Cross-Site Scripting (XSS)

**Current State:** 
CyberAI currently has no schema for HTTP request telemetry (`HTTPEvent`) and no dedicated ingestion endpoint for it.

**Feasibility:** 
High. An `HTTPEvent` schema could be easily added to capture:
- URL / Path
- Query parameters
- Headers (User-Agent, etc.)
- Request Body
- HTTP Method

**Detection Approach:** 
Deterministic rules and behavioral patterns (e.g., regex for SQLi syntax, script tags for XSS) can be applied immediately upon ingestion. **No massive datasets or complex ML model training is required** for an initial, highly effective implementation.

**Recommendation:** **PROCEED**. This is the most logical next step.

---

### Priority 2: Authentication Telemetry Automation

**Unlocks:** True real-time Brute Force and Password Spraying detection.

**Current State:** 
Phase 3C-A implemented robust Redis-backed Brute Force and Password Spraying detection inside `AuthAgent`. However, `FirebaseAuthMiddleware` currently short-circuits on 401 Unauthorized errors *before* the request can reach the inference pipeline. The telemetry is therefore limited to what callers explicitly submit via the `/api/analyze` endpoint.

**Feasibility:** 
Medium. Requires modifying the FastAPI middleware or Firebase integration layer to dispatch an asynchronous `AuthEvent` to the inference engine whenever an authentication failure (or success) occurs, before returning the HTTP 401 response.

**Recommendation:** **DEFER**. While valuable, it is an architectural enhancement of an existing capability rather than a net-new detection vector.

---

### Priority 3: Endpoint Telemetry

**Unlocks:** Ransomware, Insider Threat (partially).

**Current State:** 
CyberAI currently has zero endpoint telemetry (no file system monitoring, no process tracking, no registry auditing).

**Feasibility:** 
Low. Simulating ransomware file encryption or pretending to analyze file handles without actual endpoint telemetry violates the core engineering principles of this project. Real endpoint telemetry requires significant architectural expansion (e.g., an endpoint agent or EDR integration).

**Recommendation:** **BLOCKED**. Do not implement Ransomware detection until a genuine endpoint event source is established.

---

### Priority 4: Advanced Network Telemetry

**Unlocks:** MITM, IP Spoofing.

**Current State:** 
Phase 3C-B established that network telemetry is limited to caller-submitted flow features (CICIDS-2017 format).

**Feasibility:** 
Low. MITM and IP Spoofing generally require deeper packet inspection (e.g., MAC address correlation, TCP sequence analysis, ARP tables) or multi-vantage-point network telemetry that the current opaque `features` dictionary does not reliably provide.

**Recommendation:** **BLOCKED**. Do not implement until deeper L2/L3 packet capture capabilities exist.

---

## 3. TARGET ARCHITECTURE

The goal is to maintain centralized risk scoring while expanding edge telemetry ingestion:

```text
                    CYBERAI
                       │
                ┌──────┴──────┐
                │   Telemetry │
                └──────┬──────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   Authentication    Network         HTTP
        │              │              │
        ▼              ▼              ▼
   AuthAgent      NetworkAgent    HTTP Detector
        │              │              │
   ┌────┴────┐    ┌────┴────┐    ┌────┴────┐
   │ Brute   │    │ ML      │    │ SQLi    │
   │ Force   │    │ ZeroDay │    │ XSS     │
   │ Spray   │    │ PortScan│    │         │
   └─────────┘    └─────────┘    └─────────┘
                       │
                       ▼
                Evidence Layer
                       │
                       ▼
                  Risk Engine
                       │
                       ▼
                    SOCAgent
```

---

## 4. NEXT MILESTONE CONCLUSION

Phase 3C-C establishes that **HTTP Telemetry** provides the best ROI. 

**Next Steps:**
1. Define the `HTTPEvent` schema.
2. Create the `HTTPDetector` module (similar to `PortScanDetector` or a dedicated `HTTPAgent`).
3. Implement deterministic SQLi and XSS detection logic.
4. Integrate into the `RiskEngine`. 

**Phase 3C-B is now officially frozen.** We will proceed with the HTTP Telemetry implementation next.
