# WebSocket — Final Verification

- Fixed `/ws/threat-stream` in `backend/app/main.py` to enforce `get_ws_authenticated_tenant_user(websocket, db, requested_tenant_id)` and register connections in `manager.tenant_rooms[tenant_id]` when `?tenant_id=<id>` is supplied.
- Updated `frontend/contexts/SocketContext.tsx` to append `?tenant_id=${encodeURIComponent(currentTid)}`, purge stream state on `tenantEpoch`, drop mismatched `tenant_id` frames, deduplicate `event_id`, and apply bounded exponential backoff (`3s -> 30s`).
- Verified by `backend/tests/test_ws_tenant_endpoint.py` (**PASS**: cross-tenant & invalid token rejected with `WS_1008`, Tenant A/B positive/negative isolation, disconnect room cleanup) and `backend/tests/test_phase4b2_websocket_pubsub.py` (**12/12 PASS**).
