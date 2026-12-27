#!/usr/bin/env bash
# ============================================================
# CyberAI Automated PostgreSQL Backup Script
# Phase 4B.5: Storage & Data Protection
# ============================================================

set -euo pipefail

# Configuration with safe production defaults
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_DB="${POSTGRES_DB:-cyberai}"
POSTGRES_USER="${POSTGRES_USER:-cyberai}"

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/cyberai_backup_${TIMESTAMP}.sql.gz"

echo "[*] CyberAI Database Backup Started at $(date)"
echo "[*] Target Database: ${POSTGRES_USER}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"
echo "[*] Backup Output: ${BACKUP_FILE}"

# Create backup directory if it does not exist
mkdir -p "${BACKUP_DIR}"

# Execute PostgreSQL Dump using native pg_dump or docker fallback
if command -v pg_dump >/dev/null 2>&1; then
    echo "[*] Executing native pg_dump..."
    PGPASSWORD="${POSTGRES_PASSWORD:-}" pg_dump -h "${POSTGRES_HOST}" -p "${POSTGRES_PORT}" -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -F c | gzip > "${BACKUP_FILE}"
elif command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -q 'cyberai-postgres'; then
    echo "[*] Executing containerized pg_dump via cyberai-postgres..."
    docker exec cyberai-postgres pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" | gzip > "${BACKUP_FILE}"
else
    echo "[-] ERROR: Neither pg_dump nor active cyberai-postgres container found!" >&2
    exit 1
fi

# Verify backup file creation and size
if [ -s "${BACKUP_FILE}" ]; then
    FILE_SIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
    echo "[+] SUCCESS: Backup created successfully (${FILE_SIZE})"
else
    echo "[-] ERROR: Backup file is empty or missing!" >&2
    rm -f "${BACKUP_FILE}"
    exit 1
fi

# Prune old backups older than RETENTION_DAYS
echo "[*] Pruning backups older than ${RETENTION_DAYS} days in ${BACKUP_DIR}..."
find "${BACKUP_DIR}" -name "cyberai_backup_*.sql.gz" -type f -mtime +"${RETENTION_DAYS}" -exec rm -f {} \;
echo "[+] Pruning complete."

echo "[*] CyberAI Database Backup Finished Successfully at $(date)"
exit 0
