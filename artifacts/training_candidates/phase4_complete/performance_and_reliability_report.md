# Phase 4 — Performance and Reliability Report

- **Indexes:** All 4 scoped tables (`threat_events`, `incidents`, `incident_notes`, `soar_actions`) have dedicated `ix_<table>_tenant_id` indexes; `user_tenant_memberships` has `ix_membership_user_status`, `ix_user_tenant_memberships_user_id`, and `ix_user_tenant_memberships_tenant_id`.
- **Measured scoped query test:** `test_scoped_search_latency_and_isolation_200_incidents` executes `search_incidents(db, tenant_id="tenant-a", page=1, page_size=50)` over 200 incidents (100 per tenant) in well under the 1,000 ms guard (full pytest suite of 332 tests runs in `7.23s`).
- **WebSocket scalability:** `ConnectionManager.tenant_rooms` delivers tenant-scoped broadcasts directly to the target tenant's socket set (`O(|tenant_sockets|)` instead of scanning all active connections) and prunes empty rooms on disconnect.
- **Reliability:** Atomic transactions preserved in `IncidentManager` and `SOARService`; Redis Pub/Sub outage degrades gracefully to tenant-isolated local delivery.
