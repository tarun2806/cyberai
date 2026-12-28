# Phase 4.3.1.1 — SQLite Foreign-Key Verification

## Environment

- Python: `3.14.0`, SQLite: `3.50.4`
- Target DB: fresh temporary directory (`tempfile.TemporaryDirectory`)
- Existing dev DBs (`./backend/data/cyberai.db`, `./data/cyberai.db`) were **never** modified.

## `PRAGMA foreign_key_list` After `008_phase43_tenant_fks`

| Table | PRAGMA Output | Target | `on_delete` |
|---|---|---|---|
| `threat_events` | `[(0, 0, 'tenants', 'tenant_id', 'id', 'NO ACTION', 'RESTRICT', 'NONE')]` | `tenants.id` | `RESTRICT` |
| `incidents` | `[(0, 0, 'tenants', 'tenant_id', 'id', 'NO ACTION', 'RESTRICT', 'NONE')]` | `tenants.id` | `RESTRICT` |
| `incident_notes` | `[(0, 0, 'tenants', 'tenant_id', 'id', 'NO ACTION', 'RESTRICT', 'NONE')]` | `tenants.id` | `RESTRICT` |
| `soar_actions` | `[(0, 0, 'tenants', 'tenant_id', 'id', 'NO ACTION', 'RESTRICT', 'NONE')]` | `tenants.id` | `RESTRICT` |

## Runtime Integrity Verification (`PRAGMA foreign_keys = ON`)

| Check | Result |
|---|---|
| Index preservation (`007 -> 008`) | PASS: `threat_events` 14/14, `incidents` 21/21, `incident_notes` 6/6, `soar_actions` 10/10 |
| Legacy `NULL` `tenant_id` preserved (`007 -> 008`) | PASS: all 4 tables `total=1, non_null_tenant_id=0` |
| Valid tenant-owned inserts into all 4 tables | PASS |
| Invalid `threat_events.tenant_id` | PASS (`FOREIGN KEY constraint failed`) |
| Invalid `incidents.tenant_id` | PASS (`FOREIGN KEY constraint failed`) |
| Invalid `incident_notes.tenant_id` | PASS (`FOREIGN KEY constraint failed`) |
| Invalid `soar_actions.tenant_id` (all NOT NULL cols populated) | PASS (`FOREIGN KEY constraint failed`) |
| Deleting referenced tenant `'t-1'` | PASS (`FOREIGN KEY constraint failed`, `ON DELETE RESTRICT`) |
| Downgrade `008 -> 007` | PASS: all 4 `PRAGMA foreign_key_list` outputs `[]`, all 2 rows/table preserved |
| Re-upgrade `007 -> 008` | PASS: all 4 `RESTRICT` FKs restored, `total=2, non_null_tenant_id=1` per table |
| Idempotent re-run of `upgrade head` | PASS |

## PostgreSQL Status

Live PostgreSQL validation remains outstanding (`psql`/`postgres` not installed; Docker socket permission denied in this environment).
