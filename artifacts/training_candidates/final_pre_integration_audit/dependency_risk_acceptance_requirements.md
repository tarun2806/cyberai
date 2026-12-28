# Dependency Risk Acceptance Requirements

- **Current `npm audit`:** **`4 high, 0 critical, 0 moderate, 0 low`** (down from `25`).
- **Chain:** `firebase@12.8.0` → `@firebase/firestore@4.10.0` / `@firebase/firestore-compat@0.4.4` → `@grpc/grpc-js@1.9.16`.
- **Advisories:** `GHSA-m9gg-hp2v-232j` and `GHSA-f596-whhp-79r4` (gRPC **server** advisories, unreachable in browser HTTPS client).
- **Remediation:** Breaking major `firebase@13.5.1` deferred post-RC (`--force` avoided).
- **Required action:** Release-owner sign-off on PR documenting acceptance of these 4 unreachable transitive advisories.
