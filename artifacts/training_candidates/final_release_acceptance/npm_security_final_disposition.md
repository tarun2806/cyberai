# npm Security — Final Disposition

- **Current `npm audit --json` result:** **`4 high, 0 critical, 0 moderate, 0 low`** (reduced from `25`).
- **Single transitive chain:** `firebase@12.8.0` → `@firebase/firestore@4.10.0` / `@firebase/firestore-compat@0.4.4` → `@grpc/grpc-js@1.9.16`.
- **Advisories:** `GHSA-m9gg-hp2v-232j` and `GHSA-f596-whhp-79r4` (gRPC **server** advisories).
- **Disposition:** Unreachable in CyberAI's browser/HTTPS Firebase client usage (`frontend/lib/firebase.ts`). Upgrade requires breaking major `firebase@13.5.1` (deferred; `--force` avoided).

## Release-Owner Risk Acceptance Statement (Pending Signature)

> *"Release owner acknowledges the 4 transitive HIGH advisories in `@grpc/grpc-js@1.9.16` under `firebase@12.8.0` (`GHSA-m9gg-hp2v-232j`, `GHSA-f596-whhp-79r4`) are server-side gRPC advisories unreachable in the browser HTTPS client, and schedules `firebase@13.x` migration post-RC."*
> **Status:** PENDING EXPLICIT RELEASE-OWNER APPROVAL (not fabricated).
