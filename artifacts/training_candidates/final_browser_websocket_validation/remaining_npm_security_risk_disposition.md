# Remaining npm Security Risk Disposition

- **`npm audit` totals:** **`4 high, 0 critical, 0 moderate, 0 low`** (reduced from `25`).
- **Affected chain:** `firebase@12.8.0` → `@firebase/firestore@4.10.0` / `@firebase/firestore-compat@0.4.4` → `@grpc/grpc-js@1.9.16`.
- **Advisories:** `GHSA-m9gg-hp2v-232j` and `GHSA-f596-whhp-79r4` (gRPC **server** advisories).
- **Disposition:** **Not reachable in CyberAI's deployed configuration / accepted residual risk requiring release-owner approval.** CyberAI uses modular `firebase/auth` and `firebase/firestore` client SDKs over HTTPS/WebChannel and never runs a gRPC server. Fixing requires breaking major upgrade `firebase@13.5.1` (`npm audit fix --force` intentionally avoided).
