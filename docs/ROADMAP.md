# CyberAI — Roadmap

Organized by product capability and actual current state (no release dates invented).

## Implemented
- Multi-tenant workspace architecture (`tenants`, `user_tenant_memberships`, `ON DELETE RESTRICT` FKs, IDOR protection).
- Fail-closed detection pipelines for network (78-feature CICIDS), malware (alert-only), and phishing (URL + email v2).
- Canonical evidence contract (`CanonicalEvidence`) and tenant-scoped persistence (`canonical_evidence`, migration `009`).
- Incident correlation, attack-chain reconstruction, MITRE ATT&CK enrichment, and analyst notes.
- Controlled SOAR workflow with confirmation tokens, dry-run mode, and idempotency keys.
- Hash-chained forensic audit logging (`audit_logs`, `threat_events`).
- Redis-backed rate limiting and multi-worker tenant-isolated WebSocket Pub/Sub (`/ws/threat-stream`).
- Next.js 16 SOC dashboard, tenant switcher, workspace views, and Firebase Auth fail-closed guards.
- Optional, isolated email candidate shadow scoring (`EmailShadowScoringService`, default disabled).

## In Progress
- Gathering operational comparison data safely in observational shadow mode (requires explicit enablement and human review).

## Planned
- Persistent database/storage backend for email shadow observations (replacing in-memory ring buffer).
- Optional startup pre-warming of shadow model artifacts to remove ~`3.5 s` first-call cold load when enabled.
- Reduce Pydantic v2 / FastAPI deprecation warnings in test suite.

## Blocked
- **Promoting a modern phishing email model (`tfidf_logreg_w12`):** Blocked pending real, consented, timestamped `2023–2026` paired legitimate (`ham`) and phishing email evaluation data.
- **General-purpose phishing URL candidate promotion:** Blocked due to scheme-less URL population mismatch on external legacy datasets.

## Deferred
- Automatic malware remediation actions (kept alert-only by security policy).
- Cloud/external LLM model hosting dependencies.
