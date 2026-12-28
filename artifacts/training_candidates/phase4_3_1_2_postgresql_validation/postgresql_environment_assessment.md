# Phase 4.3.1.2 — PostgreSQL Environment Assessment

## Availability Check

| Component | Status | Detail |
|---|---|---|
| `psql` / `pg_isready` / `postgres` / `initdb` | Not installed | Not present on `PATH` |
| Homebrew PostgreSQL (`/opt/homebrew/opt/postgresql*`, `/usr/local/opt/postgresql*`) | Not installed | `/usr/local/bin/brew` is available, no PostgreSQL formula present |
| Docker CLI (`/usr/local/bin/docker`) | Present, daemon blocked | `/var/run/docker.sock` and `~/.docker/run/docker.sock` return `Operation not permitted` / `permission denied` |
| Python driver `psycopg` | Installed (`3.3.9`) | `psycopg2`, `asyncpg`, `pg8000` not installed |
| SQLAlchemy / Alembic | Installed | `sqlalchemy 2.0.45`, `alembic 1.18.0` |
| `CYBERAI_PG_TEST_URL` / `POSTGRES*` env vars | Unset | No live PostgreSQL endpoint configured |
| Existing Compose spec | `docker-compose.yml` | Defines `postgres:16-alpine` service + `migration` service running `alembic upgrade head` |
| CI workflows (`.github/workflows/`) | None present | No GitHub Actions workflow files exist in repo |

## Assessment

A live PostgreSQL instance **cannot** be provisioned from inside this environment (no local server binaries and Docker daemon socket is denied). Accordingly:
- Live PostgreSQL execution is **not claimed**.
- Offline DDL compilation with SQLAlchemy's `postgresql+psycopg` dialect was executed for migrations `001`, `007`, and `008`.
- A CI-ready, environment-gated pytest integration suite (`backend/tests/test_postgresql_tenant_migration.py`) was created and skips cleanly when `CYBERAI_PG_TEST_URL` is unset.

## Recommended Provisioning Approach

1. Start `postgres:16-alpine` (e.g., via Docker outside the sandbox or in CI).
2. Export `CYBERAI_PG_TEST_URL="postgresql+psycopg://<user>:<pass>@localhost:5432/postgres"` (never hardcode credentials).
3. Run `python3 -m pytest backend/tests/test_postgresql_tenant_migration.py -v`.
