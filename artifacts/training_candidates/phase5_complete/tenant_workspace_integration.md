# Phase 5 — Tenant Workspace Integration

- **Provider:** `frontend/contexts/TenantContext.tsx` mounted in `frontend/app/layout.tsx` inside `<AuthProvider>` and wrapping `<SocketProvider>`.
- **Switcher UI:** `frontend/components/TenantSwitcher.tsx` rendered in `frontend/components/TopBar.tsx` with `aria-haspopup="listbox"`, `aria-expanded`, `role="option"`, active workspace name, `personal`/`organization` icon, and role badge.
- **State lifecycle on switch (`switchTenant`):**
  1. Verifies target exists in backend-returned `memberships`.
  2. Updates `setActiveTenantId()` in `lib/api.ts` (`X-Tenant-ID` header).
  3. Increments `tenantEpoch`, triggering immediate state clearing on `/dashboard/workspace` and WebSocket reconnect/stream purge in `SocketContext`.
  4. Never treats client-stored `cyberai_active_tenant_id` as authorization; backend re-verifies every request.
