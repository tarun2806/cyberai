#!/usr/bin/env bash
# ============================================================
# CyberAI PostgreSQL Database Restore Script
# Phase 4B.5: Storage & Data Protection
# ============================================================

set -euo pipefail

BACKUP_FILE="${1:-}"
CONFIRM_FLAG="${2:-}"

# Configuration
POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
TARGET_DB="${TARGET_DB:-cyberai_restore_test}"
POSTGRES_USER="${POSTGRES_USER:-cyberai}"

echo "[*] CyberAI Database Restore Procedure Started"

if [ -z "${BACKUP_FILE}" ]; then
    echo "[-] ERROR: Backup file path required as first argument!" >&2
    echo "    Usage: $0 <path_to_backup.dump> --confirm-destructive-restore" >&2
    exit 1
fi

if [ ! -f "${BACKUP_FILE}" ]; then
    echo "[-] ERROR: Backup file '${BACKUP_FILE}' not found!" >&2
    exit 1
fi

# Safety Check: Require explicit confirmation before destructive --clean restore on ANY target DB.
if [ "${TARGET_DB}" = "cyberai" ] && [ "${CONFIRM_FLAG}" != "--force-production-overwrite" ]; then
    echo "[-] SAFETY BLOCK: Target database is active production database 'cyberai'!" >&2
    echo "    To restore into isolated test DB, set TARGET_DB=cyberai_restore_test (default)." >&2
    echo "    To force production overwrite, pass '--force-production-overwrite' as second argument." >&2
    exit 1
fi

if [ "${TARGET_DB}" != "cyberai" ] && [ "${CONFIRM_FLAG}" != "--confirm-destructive-restore" ]; then
    echo "[-] SAFETY BLOCK: Destructive restore (--clean --if-exists) requires explicit approval." >&2
    echo "    Pass '--confirm-destructive-restore' as second argument to proceed against '${TARGET_DB}'." >&2
    exit 1
fi

echo "[*] Restoring '${BACKUP_FILE}' into target database '${TARGET_DB}' on ${POSTGRES_HOST}:${POSTGRES_PORT}..."

# Consistent custom-format archive restore using pg_restore (matches backup_database.sh).
if command -v pg_restore >/dev/null 2>&1; then
    echo "[*] Verifying archive header via pg_restore --list..."
    pg_restore --list "${BACKUP_FILE}" >/dev/null
    echo "[*] Executing native pg_restore..."
    PGPASSWORD="${POSTGRES_PASSWORD:-}" pg_restore \
        -h "${POSTGRES_HOST}" \
        -p "${POSTGRES_PORT}" \
        -U "${POSTGRES_USER}" \
        -d "${TARGET_DB}" \
        --clean \
        --if-exists \
        --no-owner \
        --no-acl \
        --exit-on-error \
        "${BACKUP_FILE}"
elif command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -q 'cyberai-postgres'; then
    echo "[*] Executing containerized pg_restore via cyberai-postgres..."
    docker exec -i cyberai-postgres pg_restore \
        -U "${POSTGRES_USER}" \
        -d "${TARGET_DB}" \
        --clean \
        --if-exists \
        --no-owner \
        --no-acl \
        --exit-on-error < "${BACKUP_FILE}"
else
    echo "[-] ERROR: Neither pg_restore nor active cyberai-postgres container found!" >&2
    exit 1
fi

echo "[+] SUCCESS: Database restoration completed into '${TARGET_DB}'."
exit 0
