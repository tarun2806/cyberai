# Security Residual Risk

- **Open `npm audit` findings:** **`4 high, 0 critical, 0 moderate, 0 low`** (down from `25`).
- **Dependency chain:** `firebase@12.8.0` → `@firebase/firestore@4.10.0` / `@firebase/firestore-compat@0.4.4` → `@grpc/grpc-js@1.9.16`.
- **Advisories:** `GHSA-m9gg-hp2v-232j` and `GHSA-f596-whhp-79r4` (gRPC **server** advisories; unreachable in CyberAI's browser/HTTPS client SDK usage).
- **Remediation:** Breaking major upgrade `firebase@13.5.1` deferred post-RC (`--force` avoided).

## Release-Owner Risk Acceptance Statement (Pending Signature)

> *"Release owner accepts the 4 unreachable transitive HIGH advisories in `@grpc/grpc-js@1.9.16` under `firebase@12.8.0` (`GHSA-m9gg-hp2v-232j`, `GHSA-f596-whhp-79r4`) for the current release candidate, with `firebase@13.x` migration scheduled as a dedicated follow-up task."*
> **Status:** PENDING EXPLICIT APPROVAL (not fabricated).
