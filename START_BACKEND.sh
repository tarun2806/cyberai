#!/usr/bin/env bash
set -euo pipefail

# CyberAI Backend Start Script
# Usage:
#   ./START_BACKEND.sh         # development (127.0.0.1, --reload)
#   ENVIRONMENT=production ./START_BACKEND.sh  # production (no reload, explicit host/port/workers)

echo "[*] Starting CyberAI Backend Server..."

cd "$(dirname "$0")/backend" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
    echo "[-] ERROR: python3 is not installed." >&2
    exit 1
fi

if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d ".venv" ]; then
    source .venv/bin/activate
fi

if ! python3 -c "import uvicorn" >/dev/null 2>&1; then
    echo "[-] ERROR: uvicorn is not installed. Run: pip install -r requirements.txt" >&2
    exit 1
fi

if [ -z "${FIREBASE_CREDENTIALS_PATH:-}" ] && [ -z "${GOOGLE_APPLICATION_CREDENTIALS:-}" ] && [ -z "${FIREBASE_AUTH_EMULATOR_HOST:-}" ]; then
    echo "[!] WARNING: No Firebase credential env var set (FIREBASE_CREDENTIALS_PATH / GOOGLE_APPLICATION_CREDENTIALS / FIREBASE_AUTH_EMULATOR_HOST)." >&2
fi

ENV_MODE="${ENVIRONMENT:-development}"
PORT="${PORT:-8000}"

if [ "${ENV_MODE}" = "production" ]; then
    HOST="${HOST:-0.0.0.0}"
    WORKERS="${WORKERS:-2}"
    echo "[*] Production mode: http://${HOST}:${PORT} (workers=${WORKERS}, reload=disabled)"
    exec python3 -m uvicorn app.main:app --host "${HOST}" --port "${PORT}" --workers "${WORKERS}" --no-server-header
else
    HOST="${HOST:-127.0.0.1}"
    echo "[*] Development mode: http://${HOST}:${PORT} (reload=enabled)"
    exec python3 -m uvicorn app.main:app --host "${HOST}" --port "${PORT}" --reload
fi
