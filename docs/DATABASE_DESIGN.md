# CyberAI — Database Design

Derived directly from `backend/app/db/models.py` and Alembic migrations `001_initial_schema.py` through **`012_auditlog_tenant_fk.py`** (current migration head: `012_auditlog_tenant_fk`).

## Supported Database Engines
- **Production:** PostgreSQL 16 (connection pooling configured via `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_PRE_PING`, `DB_POOL_RECYCLE`).
- **Development / CI Unit Tests:** SQLite (`DATABASE_URL=sqlite:///...`). Rejected in `ENVIRONMENT=production`.

## Complete Entity-Relationship Diagram

```mermaid
erDiagram
    TENANTS ||--o{ USER_TENANT_MEMBERSHIPS : "has members"
    TENANTS ||--o{ THREAT_EVENTS : "scopes (RESTRICT, nullable legacy)"
    TENANTS ||--o{ INCIDENTS : "scopes (RESTRICT, nullable legacy)"
    TENANTS ||--o{ INCIDENT_NOTES : "scopes (RESTRICT, nullable legacy)"
    TENANTS ||--o{ SOAR_ACTIONS : "scopes (RESTRICT, nullable legacy)"
    TENANTS ||--o{ CANONICAL_EVIDENCE : "owns (RESTRICT, NOT NULL)"
    THREAT_EVENTS ||--o{ DECISION_OUTCOMES : "reviewed by"
    INCIDENTS ||--o{ THREAT_EVENTS : "correlates (incident_id)"
    INCIDENTS ||--o{ INCIDENT_NOTES : "annotated by (incident_id)"
    INCIDENTS ||--o{ SOAR_ACTIONS : "triggers (incident_id)"
    INCIDENTS ||--o{ CANONICAL_EVIDENCE : "references (incident_id)"

    TENANTS {
        string id PK
        string name
        string slug UK
        string tenant_type
        bool is_active
        datetime created_at
    }
    USER_TENANT_MEMBERSHIPS {
        int id PK
        string user_id
        string tenant_id FK
        string role
        string status
        datetime created_at
    }
    THREAT_EVENTS {
        int id PK
        string tenant_id FK
        datetime timestamp
        int threat_score
        string severity
        string incident_id
        string fingerprint
        string previous_hash
        string event_hash
        json model_versions_used
    }
    DECISION_OUTCOMES {
        int id PK
        int event_id FK
        string outcome
        datetime resolved_at
        string user_id
    }
    INCIDENTS {
        int id PK
        string incident_id UK
        string tenant_id FK
        string status
        string severity
        float aggregate_score
        string assigned_to
        json attack_chain
        json attack_techniques
    }
    INCIDENT_NOTES {
        int id PK
        string tenant_id FK
        string incident_id
        string author
        text content
        datetime created_at
    }
    SOAR_ACTIONS {
        int id PK
        string tenant_id FK
        string action_id UK
        string incident_id
        string playbook_id
        string action_type
        string status
        bool dry_run
        string idempotency_key UK
    }
    CANONICAL_EVIDENCE {
        string id PK
        string schema_version
        string tenant_id FK
        string incident_id
        string source_module
        string analysis_status
        float confidence
        float risk_score
        string model_name
        string model_version
        datetime observed_at
    }
    AUDIT_LOGS {
        int id PK
        string user_id
        string action
        string resource
        bool success
        json metadata
        string previous_hash
        string entry_hash
        datetime timestamp
    }
    USER_PREFERENCES {
        int id PK
        string user_id UK
        bool email_alerts
        bool two_factor_enabled
        int session_timeout
    }
    USER_SESSIONS {
        int id PK
        string session_id UK
        string user_id
        datetime expires_at
        bool is_active
    }
    ATTACK_CHAINS {
        int id PK
        string source_ip
        string user_id
        json chain_data
        string status
        string chain_hash
    }
```

## Table Inventory & Constraints

| Table | PK | Foreign Keys / Delete Rule | Notable Unique Constraints & Indexes |
|---|---|---|---|
| `tenants` | `id` (UUID str) | — | `slug` UNIQUE; `is_active`, `created_at` |
| `user_tenant_memberships` | `id` | `tenant_id -> tenants.id` (`RESTRICT`) | UNIQUE(`user_id`, `tenant_id`); `ix_membership_user_status` |
| `threat_events` | `id` | `tenant_id -> tenants.id` (`RESTRICT`, nullable) | `incident_id`, `fingerprint`, `previous_hash`, `event_hash` |
| `decision_outcomes` | `id` | `event_id -> threat_events.id` | `event_id` |
| `user_preferences` | `id` | — | `user_id` UNIQUE |
| `audit_logs` | `id` | — | `previous_hash`, `entry_hash`, `action`, `timestamp` (hash-chained) |
| `user_sessions` | `id` | — | `session_id` UNIQUE; `user_id` |
| `attack_chains` | `id` | — | `chain_hash`, `source_ip`, `user_id` |
| `incidents` | `id` | `tenant_id -> tenants.id` (`RESTRICT`, nullable) | `incident_id` UNIQUE; composite indexes on `(source_ip, last_seen)`, `(user_id, last_seen)`, `(status, last_seen)`, `(assigned_to, last_seen)` |
| `incident_notes` | `id` | `tenant_id -> tenants.id` (`RESTRICT`, nullable) | `ix_incident_notes_incident_created` |
| `soar_actions` | `id` | `tenant_id -> tenants.id` (`RESTRICT`, nullable) | `action_id` UNIQUE, `idempotency_key` UNIQUE; `ix_soar_incident_requested`, `ix_soar_playbook_status` |
| `canonical_evidence` | `id` (UUID str) | `tenant_id -> tenants.id` (`RESTRICT`, NOT NULL) | `ix_canonical_evidence_tenant_observed`, `ix_canonical_evidence_tenant_incident`, `ix_canonical_evidence_tenant_module` |

## Migration History (`backend/alembic/versions/`)
1. `001_initial_schema.py` — Core threat, audit, preference, session, outcome, and attack-chain tables.
2. `002_phase3d2_incident_management.py` — `incidents`, `incident_notes`, deduplication fingerprint.
3. `003_phase3d4_attack_chain.py` — `attack_chain` column on `incidents`.
4. `004_phase5_mitre.py` — `attack_techniques` JSON column on `incidents`.
5. `005_phase5_soar.py` — `soar_actions` table.
6. `006_phase5_search.py` — Search/query indexes.
7. `007_phase43_multi_tenant.py` — `tenants`, `user_tenant_memberships`, nullable `tenant_id` columns.
8. `008_phase43_tenant_fks.py` — `ON DELETE RESTRICT` tenant foreign keys on `threat_events`, `incidents`, `incident_notes`, `soar_actions`.
9. `009_phase72_canonical_evidence.py` — `canonical_evidence` table.
10. `010_auditlog_tenant_id.py` — Indexed `audit_logs.tenant_id` column with metadata JSON backfill.
11. `011_attestation_payload.py` — `threat_events.attestation_payload` JSON column for independent HMAC verification.
12. `012_auditlog_tenant_fk.py` — `ON DELETE RESTRICT` foreign key on `audit_logs.tenant_id -> tenants.id` (head).
