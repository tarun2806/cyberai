# Phase 5 — WebSocket Frontend Integration

Upgraded `frontend/contexts/SocketContext.tsx`:

- **Tenant switch safety:** Subscribes to `tenantEpoch` from `useTenant()`. On every tenant switch, immediately clears `lastEvent`, `stream`, `lastIncidentEvent`, and `seenEventIdsRef`, closes the old socket (`code 1000, 'tenant_switch'`), and reconnects.
- **Defense-in-depth filtering:** Drops frames whose `data.tenant_id` differs from the active tenant ID (in addition to strict server-side isolation in `ConnectionManager.tenant_rooms`).
- **Event deduplication:** Bounded `Set<string>` (`max 200` `event_id`s).
- **Exponential backoff fix:** Changed `3000 * Math.pow(2, 0)` (constant 3s bug) to `Math.min(30000, 3000 * Math.pow(2, attempt))` with reset on `onopen`.
- **Connection status indicator:** Exposes `connectionState` (`'connected' | 'connecting' | 'disconnected'`), rendered live in `TopBar.tsx` and `/dashboard/workspace`.
