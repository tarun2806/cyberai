# CyberAI — Phase 4.1 Recommended Implementation Sequence

1. **Phase 4.2 — Canonical Evidence Envelope & Fail-Closed Parity:** Bring `MalwareAgent` and `PhishingAgent` up to `NetworkAgent`'s Phase 3.5 fail-closed standard (`None` / `not_evaluated` / `invalid_input`), and implement the shared evidence envelope Pydantic schema.
2. **Phase 4.3 — Multi-Tenant Database Foundation:** Add `tenant_id` across core tables via Alembic migration, enforce tenant scoping in CRUD/APIs/RBAC, and add composite indexes.
3. **Phase 4.4 — Cross-Module Correlation & Lifecycle Hardening:** Add `NEW`/`REOPENED`/`FALSE_POSITIVE`/`DUPLICATE` states, strict transition validation, and entity-based correlation rules (never IP/CDN/timestamp alone).
4. **Phase 4.5 — Frontend Unified Investigation Flow & Typed API Client:** Type `network/page.tsx` with `NetworkAnalyzeResponse` and display `evidence_coverage` + `analysis_status` across all module views.
5. **Phase 4.6 — Async Queue & Scalability:** Introduce background ingestion workers before onboarding desktop/browser/email agents.
