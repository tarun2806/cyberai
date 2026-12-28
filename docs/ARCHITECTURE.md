# CyberAI — System Architecture

This document reflects the actual implemented codebase (`backend/app/` and `frontend/app/`).

## 1. High-Level System Architecture

```mermaid
flowchart LR
    U["Browser / Analyst"] --> FE["Next.js 16 Frontend (App Router)"]
    FE -->|REST + Bearer Token| API["FastAPI Backend"]
    FE -->|WSS /ws/threat-stream| WS["WebSocket Hub"]
    API --> AUTH["FirebaseAuthMiddleware + RBAC"]
    AUTH --> IE["InferenceEngine + SOCAgent"]
    IE --> ML["Production ML Models (artifacts/)"]
    IE --> SH["EmailShadowScoringService (optional, disabled)"]
    IE --> DB[("PostgreSQL / SQLite")]
    API --> RD[("Redis 7 (Rate Limit + Pub/Sub)")]
    RD --> WS
```

## 2. Backend Component Architecture

```mermaid
flowchart TD
    M["app/main.py"] --> R["app/api/* (14 routers)"]
    R --> D["Dependencies & RBAC"]
    R --> IE["InferenceEngine"]
    IE --> PA["PhishingAgent"]
    IE --> MA["MalwareAgent"]
    IE --> NA["NetworkAgent"]
    IE --> SA["SOCAgent"]
    IE --> CA["ConfidenceAgent"]
    SA --> IM["IncidentManager + DeduplicationEngine"]
    SA --> CE["CanonicalEvidence + EvidenceService"]
    SA --> AU["Auditor (hash-chained audit_logs)"]
    SA --> SO["SOAR Service + PolicyEngine"]
    R -.->|"Non-blocking, disabled by default"| ES["EmailShadowScoringService"]
```

## 3. Event Processing & SOC Analysis Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI Router
    participant I as InferenceEngine
    participant G as Detection Agents
    participant S as SOCAgent
    participant D as Database
    participant W as WebSocket Hub
    C->>A: POST /api/analyze (or module endpoint)
    A->>I: analyze_event(request, audit_metadata, db)
    I->>G: observe() -> decide() (fail-closed)
    G-->>I: Scores or INVALID_INPUT / FAIL_SUSPICIOUS
    I->>S: Risk fusion + ConfidenceAgent + correlation
    S->>D: Persist ThreatEvent, Incident, CanonicalEvidence, AuditLog
    S-->>A: ThreatAnalysisResponse
    A->>W: broadcast(result)
    A-->>C: JSON response
```

## 4. Authentication & Multi-Tenant Isolation Flow

```mermaid
flowchart TD
    REQ["Incoming HTTP / WS Request"] --> FB["FirebaseAuthMiddleware / ws_auth"]
    FB -->|Invalid/Missing Token| R401["401 Unauthorized / WS Reject"]
    FB -->|Valid Token| RBAC["RBAC (viewer/analyst/admin/owner)"]
    RBAC --> TM["user_tenant_memberships lookup"]
    TM -->|Not active member| R403["403 Forbidden"]
    TM -->|Verified TenantContext| SC["Tenant-Scoped Query / Mutation"]
```

## 5. Canonical Evidence Lifecycle

```mermaid
flowchart LR
    AG["Network / Malware / Phishing Agent"] --> AD["adapt_*_evidence()"]
    AD --> VAL["CanonicalEvidence (Pydantic v2, extra=forbid)"]
    VAL --> ES["EvidenceService.persist() (idempotent UUID)"]
    ES --> DB[("canonical_evidence (tenant_id FK)")]
    DB --> API["/api/tenants/{tenant_id}/evidence/*"]
    DB --> WS["publish_evidence_created() (tenant room)"]
```

## 6. Real-Time WebSocket Event Flow

```mermaid
sequenceDiagram
    participant B as Browser SocketContext
    participant W as /ws/threat-stream
    participant A as ws_auth
    participant R as Redis Pub/Sub
    B->>W: Connect (?tenant_id=...)
    W->>A: Verify token + active tenant membership
    A-->>W: Authorized (user_info, tenant_ctx)
    W-->>B: Accept subprotocol & join tenant room
    R-->>W: Tenant-scoped event message
    W-->>B: Deliver strictly to tenant room sockets
```

## 7. SOAR Decision & Execution Flow

```mermaid
flowchart TD
    INC["Correlated Incident"] --> POL["PolicyEngine (malware alert-only)"]
    POL -->|Disallowed| DENY["Alert Only / No Automated Action"]
    POL -->|Allowed| REQ["SOARAction (REQUESTED / DRY_RUN)"]
    REQ -->|requires_confirmation=true| CONF["Analyst Confirmation Token"]
    CONF --> EXEC["Execute (idempotency_key enforced)"]
    EXEC --> REC["Record SUCCEEDED / FAILED / CANCELLED"]
```

## 8. Key Layer Notes
- **Frontend (`frontend/`):** Next.js 16.5.3 (App Router, Turbopack), React, TypeScript, `AuthContext`, `TenantContext`, `SocketContext`, and centralized `lib/api.ts`.
- **ML Artifact Loading:** `ModelLoader` verifies all 27 production artifacts against `artifacts/artifacts_manifest.json` SHA-256 checksums.
- **Shadow Scoring Isolation:** `EmailShadowScoringService` uses a bounded `ThreadPoolExecutor(max_workers=2)` and `BoundedSemaphore(max_inflight=8)`. The API hot path calls non-blocking `submit_shadow()` after production scoring and discards its result.
- **Middleware Stack (`app/main.py`):** `SecurityHeadersMiddleware`, `PrometheusMetricsMiddleware`, `RateLimitMiddleware` (Redis-backed when enabled), `FirebaseAuthMiddleware`, and `CORSMiddleware`.
