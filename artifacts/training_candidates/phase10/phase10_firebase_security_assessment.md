# Phase 10 — Firebase & npm Security Assessment (`BLK-8-004`)
- **Classification:** `BLOCKED` (No silent risk acceptance; awaiting owner decision)
- Live `npm audit` result: **`4 high, 0 critical, 0 moderate, 0 low`**
- Chain: `firebase@12.8.0` → `@firebase/firestore` → `@firebase/firestore-compat` → `@grpc/grpc-js` (server-side gRPC, unreachable in browser client).
- Fix available per `npm audit`: major upgrade `firebase@13.5.1` (`isSemVerMajor: true`).
