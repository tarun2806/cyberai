# WebSocket Isolation Verification

- **Backend:** `ConnectionManager.tenant_rooms`, `join_tenant_room()`, disconnect pruning, tenant-scoped Redis Pub/Sub envelopes, and `get_ws_authenticated_tenant_user()` verified (`test_websocket_tenant_isolation_and_cleanup` PASS; `test_phase4b2_websocket_pubsub.py` `12/12` PASS).
- **Frontend:** `SocketContext.tsx` tears down the prior socket, clears `stream`/`lastEvent`/`lastIncidentEvent`/`seenEventIdsRef` on `tenantEpoch`, drops mismatched `tenant_id` frames, deduplicates `event_id`, and uses bounded exponential backoff (`3s -> 30s`).
- Live browser multi-tenant WS switching against the Auth Emulator stack remains pending full emulator startup.
