# Phase 4 — Incident Correlation & Search Integration

## Changes Implemented

- `backend/app/core/incident_manager.py`:
  - `process_event(..., tenant_id=None)` resolves tenant from explicit argument or `event_data.get("tenant_id")`.
  - `_find_matching_incident(..., tenant_id=None)` filters both `Incident.tenant_id == tenant_id` and Rule F `ThreatEvent.tenant_id == tenant_id` when set.
  - `_create_incident(..., tenant_id=None)` persists `tenant_id` on new `Incident` rows.
  - `add_note(..., tenant_id=None)` rejects cross-tenant notes (`TenantAccessError(403)`) and inherits `incident.tenant_id` onto `IncidentNote`.
- `backend/app/core/incident_search.py`:
  - Added optional `tenant_id` filter on `Incident.tenant_id` and on the `destination_ip` `ThreatEvent` `EXISTS` subquery.
  - Fixed pre-existing bug on line 368: `_record_search_metrics("success", total)` → `record_search_metrics("success", total)`.

## Verified Behavior

Identical `source_ip` (`192.0.2.99`) and `user_email` (`shared@example.com`) across `tenant-a`, `tenant-b`, and a legacy `NULL` incident produce **three separate incidents**; follow-up events for `tenant-a` attach only to `tenant-a`; `search_incidents(tenant_id="tenant-a")` returns only `tenant-a`.
