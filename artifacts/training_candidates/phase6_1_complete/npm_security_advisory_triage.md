# Phase 6.1 — npm Security Advisory Triage & Remediation

## Summary

| Stage | Total | Critical | High | Moderate | Low |
|---|---|---|---|---|---|
| Before remediation | **25** | **4** | **13** | **7** | **1** |
| After `npm audit fix --legacy-peer-deps` | 14 | 1 | 6 | 7 | 0 |
| After `next@16.5.3` + `eslint-config-next@16.5.3` | **4** | **0** | **4** | **0** | **0** |

## Remediated (21 of 25 Eliminated — Zero Breaking Major Upgrades)

- **CRITICAL eliminated (4/4):** `next` (`16.0.7 -> 16.5.3`), `cross-spawn`, `protobufjs`, `websocket-driver`.
- **HIGH eliminated (9/13):** `axios`, `brace-expansion`, `browserslist`, `es-toolkit`, `flatted`, `form-data`, `js-yaml`, `minimatch`, `picomatch`, `postcss`, `sharp`, `zod` (via `audit fix` and `next@16.5.3` / `eslint-config-next@16.5.3`).
- **MODERATE eliminated (7/7):** `@humanfs/node`, `@protobufjs/utf8`, `ajv`, `baseline-browser-mapping`, `follow-redirects`, `postcss-selector-parser`, `semver`.
- **LOW eliminated (1/1):** `@babel/core`.

## Remaining Advisories (4 High, Single Transitive Chain)

| Package | Direct | Fix Available | Disposition |
|---|---|---|---|
| `@grpc/grpc-js` (`<=1.13.5`) | No | `firebase@13.5.1` (`isSemVerMajor=True`) | **Transitive — server-side gRPC config/handler advisories.** CyberAI frontend uses Firebase Web Auth/client SDK over HTTPS, not a gRPC server. |
| `@firebase/firestore` | No | `firebase@13.5.1` (`isSemVerMajor=True`) | Propagated from `@grpc/grpc-js`. |
| `@firebase/firestore-compat` | No | `firebase@13.5.1` (`isSemVerMajor=True`) | Propagated from `@firebase/firestore`. |
| `firebase` | Yes (`^12.6.0`) | `firebase@13.5.1` (`isSemVerMajor=True`) | Deferred to dedicated breaking major upgrade task (do not run `npm audit fix --force`). |
