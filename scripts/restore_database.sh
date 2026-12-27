#!/usr/bin/env bash
# ============================================================
# CyberAI PostgreSQL Database Restore Script
# Phase 4B.5: Storage & Data Protection
# ============================================================

set -euo pipefail

BACKUP_FILE="${1:-}"
FORCE_OVERWRITE="${2:-}"

# Configuration
POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
TARGET_DB="${TARGET_DB:-cyberai_restore_test}"
POSTGRES_USER="${POSTGRES_USER:-cyberai}"

echo "[*] CyberAI Database Restore Procedure Started"

if [ -z "${BACKUP_FILE}" ]; then
    echo "[-] ERROR: Backup file path required as first argument!" >&2
    echo "    Usage: $0 <path_to_backup.sql.gz> [--force-production-overwrite]" >&2
    exit 1
fi

if [ ! -f "${BACKUP_FILE}" ]; then
    echo "[-] ERROR: Backup file '${BACKUP_FILE}' not found!" >&2
    exit 1
fi

# Safety Check: Prevent accidental overwriting of active production database
if [ "${TARGET_DB}" = "cyberai" ] && [ "${FORCE_OVERWRITE}" != "--force-production-overwrite" ]; then
    echo "[-] SAFETY BLOCK: Target database is active production database 'cyberai'!" >&2
    echo "    To restore into isolated test DB, set TARGET_DB=cyberai_restore_test (default)." >&2
    echo "    To force production overwrite, pass '--force-production-overwrite' as second argument." >&2
    exit 1
fi

echo "[*] Restoring '${BACKUP_FILE}' into target database '${TARGET_DB}' on ${POSTGRES_HOST}:${POSTGRES_PORT}..."

if command -v psql >/dev/null 2>&1; then
    echo "[*] Executing psql restore..."
    PGPASSWORD="${POSTGRES_PASSWORD:-}" gunzip -c "${BACKUP_FILE}" | psql -h "${POSTGRES_HOST}" -p "${POSTGRES_PORT}" -U "${POSTGRES_USER}" -d "${TARGET_DB}"
elif command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -q 'cyberai-postgres'; then
    echo "[*] Executing containerized restore via cyberai-postgres..."
    docker exec -i cyberai-postgres sh -c "gunzip -c | psql -U ${POSTGRES_USER} -d ${TARGET_DB}" < "${BACKUP_FILE}"
else
    echo "[-] ERROR: Neither psql nor active cyberai-postgres container found!" >&2
    exit 1
fi

echo "[+] SUCCESS: Database restoration completed into '${TARGET_DB}'."
exit 0
