"""
Phase 4B.5: Storage, Backup & Data Retention Tests.

Tests covering:
1. Backup script (scripts/backup_database.sh) existence & permissions
2. Restore script (scripts/restore_database.sh) existence & permissions
3. Password security (no hardcoded passwords in shell scripts)
4. Production database restore safety guard (blocks accidental overwrite of 'cyberai')
5. Backup script graceful non-zero exit on database connection failure
6. Code audit verifying Redis key TTL bounds across components
"""

import os
import subprocess
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKUP_SCRIPT = os.path.join(REPO_ROOT, "scripts", "backup_database.sh")
RESTORE_SCRIPT = os.path.join(REPO_ROOT, "scripts", "restore_database.sh")


def test_backup_script_exists_and_executable():
    """backup_database.sh must exist and be executable."""
    assert os.path.isfile(BACKUP_SCRIPT), f"Backup script missing at {BACKUP_SCRIPT}"
    assert os.access(BACKUP_SCRIPT, os.X_OK), "backup_database.sh is not executable"


def test_restore_script_exists_and_executable():
    """restore_database.sh must exist and be executable."""
    assert os.path.isfile(RESTORE_SCRIPT), f"Restore script missing at {RESTORE_SCRIPT}"
    assert os.access(RESTORE_SCRIPT, os.X_OK), "restore_database.sh is not executable"


def test_scripts_no_hardcoded_passwords():
    """Scripts must parameterise credentials via environment variables without hardcoded plaintext passwords."""
    for script_path in [BACKUP_SCRIPT, RESTORE_SCRIPT]:
        with open(script_path, "r") as f:
            content = f.read()
        assert "POSTGRES_PASSWORD" in content
        assert "cyberai_secure_pass" not in content  # Plaintext default password must not be hardcoded in scripts


def test_restore_script_blocks_accidental_production_overwrite():
    """restore_database.sh must fail with exit code 1 if TARGET_DB=cyberai without --force flag."""
    env = os.environ.copy()
    env["TARGET_DB"] = "cyberai"

    # Create dummy file
    dummy_file = "/tmp/test_dummy_backup.sql.gz"
    with open(dummy_file, "w") as f:
        f.write("dummy")

    try:
        proc = subprocess.run(
            [RESTORE_SCRIPT, dummy_file],
            env=env,
            capture_output=True,
            text=True
        )
        assert proc.returncode != 0
        assert "SAFETY BLOCK" in proc.stderr or "SAFETY BLOCK" in proc.stdout
    finally:
        if os.path.exists(dummy_file):
            os.remove(dummy_file)


def test_backup_script_fails_gracefully_without_db():
    """backup_database.sh must fail with non-zero exit code if DB host is invalid."""
    env = os.environ.copy()
    env["POSTGRES_HOST"] = "invalid.nonexistent.local"
    env["BACKUP_DIR"] = "/tmp/test_cyberai_backups"

    proc = subprocess.run(
        [BACKUP_SCRIPT],
        env=env,
        capture_output=True,
        text=True
    )
    assert proc.returncode != 0


def test_redis_key_ttl_bounds_in_code():
    """Verify key Redis-touching modules use explicit EXPIRE / TTL bounds."""
    rate_limit_path = os.path.join(REPO_ROOT, "backend", "app", "middleware", "rate_limit.py")
    with open(rate_limit_path, "r") as f:
        content = f.read()

    assert "EXPIRE" in content or "expire" in content.lower()
