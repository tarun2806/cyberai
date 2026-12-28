# Phase 9 — Frontend Dependency Security (`BLK-8-004`)
- **Classification:** `BLOCKED` (Awaiting release-owner decision: major upgrade to `firebase@13.5.1` vs. residual-risk acceptance)
- `4 high` transitive advisories under `firebase@12.8.0` → `@firebase/firestore` → `@firebase/firestore-compat` → `@grpc/grpc-js` (server-side gRPC, unreachable in browser client).
