# Disposable Backend & Seed Setup

- **Script:** `backend/scripts/seed_e2e_tenants.py`
- **Safety guard:** Exits immediately unless `DATABASE_URL` starts with `sqlite:////tmp/` or contains `e2e`.
- **Seeded fixtures:**
  - `e2e-tenant-a` (`Acme E2E`, owner `e2e-user-a`) with `INC-E2E-A1`, `ThreatEvent`, and `E2E_SEEDED_INCIDENT` audit entry.
  - `e2e-tenant-b` (`Beta E2E`, owner `e2e-user-b`) with `INC-E2E-B1`, `ThreatEvent`, and `E2E_SEEDED_INCIDENT` audit entry.
- **Smoke test verified:** `DATABASE_URL=sqlite:////tmp/cyberai_e2e_smoke.db python3 backend/scripts/seed_e2e_tenants.py` → Exit `0` (temp DB removed immediately after).
