# CyberAI — Project Overview

## What CyberAI Is
CyberAI is a multi-tenant, AI-assisted Security Operations Center (SOC) platform that unifies **phishing detection**, **malware static-feature analysis**, and **network anomaly detection** with canonical evidence tracking, incident correlation, MITRE ATT&CK enrichment, controlled SOAR response workflows, and tamper-evident audit logging.

## Problem Statement & Objectives
Security teams often operate disconnected point tools with inconsistent scoring semantics and silent zero-filling when telemetry is incomplete. CyberAI provides:
- **Fail-closed ML inference:** Missing or invalid features produce explicit unavailable/invalid statuses instead of fabricated clean (`0.0`) scores.
- **Canonical evidence lifecycle:** Validated, tenant-scoped evidence envelopes persisted with model provenance.
- **Multi-tenant workspace isolation:** Strict server-side membership enforcement across REST APIs, WebSockets, incidents, evidence, and SOAR actions.
- **Human-governed response:** Malware remains alert-only by policy; SOAR containment actions require explicit authorization and confirmation.

## Intended Users
- **Individual security users / analysts** operating in personal workspaces.
- **Enterprise SOC teams** operating in multi-user organizations with `owner`, `admin`, `analyst`, and `viewer` roles.
- **Security engineers & reviewers** auditing ML contracts, tenant boundaries, and evidence integrity.

## Feature Implementation Status

| Capability | Status | Notes |
|---|---|---|
| Network anomaly detection (78-feature CICIDS contract) | **Implemented** | Fail-closed schema validation (`cicids_prod_78_v1`) |
| Malware static-feature detection | **Implemented** | Fail-closed validation; **alert-only** policy |
| Phishing URL & email detection (`v2` models) | **Implemented** | Fail-closed; production v2 remains authoritative |
| Research email candidate shadow scoring (`tfidf_logreg_w12`) | **Experimental / Disabled by default** | Observational only (`EMAIL_SHADOW_SCORING_ENABLED=false`) |
| Canonical evidence contract & DB persistence | **Implemented** | Pydantic v2 + `canonical_evidence` table (migration `009`) |
| Incident correlation, attack chains & MITRE ATT&CK | **Implemented** | `incidents`, `incident_notes`, `attack_chains` |
| Controlled SOAR workflow & idempotency | **Implemented** | `soar_actions`, confirmation tokens, dry-run support |
| Multi-tenant RBAC & IDOR protection | **Implemented** | `tenants`, `user_tenant_memberships`, tenant FK constraints |
| Firebase Auth (incl. emulator support) | **Implemented** | Mandatory in `live` mode |
| Redis rate limiting & WebSocket Pub/Sub | **Implemented** | Multi-worker broadcast via `/ws/threat-stream` |
| Tamper-evident hash-chained audit logs | **Implemented** | `audit_logs` & `threat_events` |
| Next.js 16 SOC dashboard & workspace switcher | **Implemented** | 17 static/dynamic routes |
| Modern 2023–2026 email model promotion | **Blocked** | Pending real, consented, timestamped paired ham/phishing data |
| Persistent shadow-scoring storage | **Planned** | Currently in-memory bounded ring buffer per tenant |

## Supported Integrations
- **Firebase Authentication** (production SDK + local emulator).
- **PostgreSQL 16** (production) and **SQLite** (local/CI tests).
- **Redis 7** (rate limiting + multi-worker WebSocket Pub/Sub).
- **Prometheus metrics** (`/api/metrics` middleware).
- **Optional LLM assistant** (`backend/app/api/agent.py`).

## Current Technical Maturity & Known Limitations
- Production email classifier (`phishing_email_logistic_v2.pkl`) uses a small 41-token TF-IDF vocabulary; candidate `tfidf_logreg_w12` (20,000 tokens) is isolated behind shadow mode pending real `2023–2026` validation data.
- Research phishing URL candidates show domain/scheme-less URL mismatch on legacy datasets and have not replaced production artifacts.
- Shadow observations are stored in-memory (`deque(maxlen=1000)` per tenant) and reset on restart.
- See [SECURITY.md](SECURITY.md) and [ROADMAP.md](ROADMAP.md) for current boundaries and next milestones.
