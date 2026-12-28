# Phase 11 — Firebase Dependency Security (`BLK-8-004`)
- **Classification:** `BLOCKED`
- `4 high` transitive advisories under `firebase@12.8.0` → `@firebase/firestore` → `@firebase/firestore-compat` → `@grpc/grpc-js` (unreachable server-side gRPC in browser client).
- `firebase@13.5.1` confirmed available on npm registry (`isSemVerMajor: true`); awaiting owner approval to upgrade or explicit risk acceptance.
