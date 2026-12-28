"""PostgreSQL migration compatibility & tenant FK integrity integration tests.

Phase 4.3.1.2:
- Completely isolated from the default SQLite test suite.
- Activated ONLY when ``CYBERAI_PG_TEST_URL`` is set in the environment
  (e.g. ``postgresql+psycopg://user:pass@localhost:5432/postgres``).
- Never uses hardcoded credentials and never connects to production or
  existing development databases.
- Creates a unique temporary PostgreSQL schema/database per run and drops it
  automatically during teardown.
"""
from __future__ import annotations

import os
import re
import uuid
from datetime import datetime, timezone

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config

PG_TEST_URL = os.getenv("CYBERAI_PG_TEST_URL")
SCOPED_TABLES = ("threat_events", "incidents", "incident_notes", "soar_actions")
_TEMP_DB_PATTERN = re.compile(r"^cyberai_mig_test_[0-9a-f]{12}$")

pytestmark = pytest.mark.skipif(
    not PG_TEST_URL,
    reason="CYBERAI_PG_TEST_URL not set; skipping live PostgreSQL migration tests",
)


def _assert_safe_test_url(url_str: str) -> sa.engine.URL:
    """Refuse URLs that look like production or match an active DATABASE_URL."""
    url = sa.engine.make_url(url_str)
    if not url.drivername.startswith("postgresql"):
        raise RuntimeError(f"CYBERAI_PG_TEST_URL must use a postgresql driver, got: {url.drivername}")
    prod_db_url = os.getenv("DATABASE_URL", "")
    if prod_db_url and prod_db_url == url_str:
        raise RuntimeError("Refusing to run PostgreSQL migration tests against DATABASE_URL")
    host = (url.host or "").lower()
    db = (url.database or "").lower()
    if any(token in host or token in db for token in ("prod", "production")):
        raise RuntimeError("Refusing to run PostgreSQL migration tests against a host/database containing 'prod'")
    return url


def _alembic_config(db_url: str) -> Config:
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    cfg = Config(os.path.join(backend_dir, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _make_isolated_db_url(base_url: str, db_name: str) -> str:
    if not _TEMP_DB_PATTERN.match(db_name):
        raise ValueError(f"Unsafe temporary database name: {db_name}")
    url = sa.engine.make_url(base_url)
    return url.set(database=db_name).render_as_string(hide_password=False)


@pytest.fixture(scope="module")
def pg_temp_db():
    """Create and tear down an isolated temporary PostgreSQL database."""
    assert PG_TEST_URL is not None
    _assert_safe_test_url(PG_TEST_URL)
    admin_engine = sa.create_engine(PG_TEST_URL, isolation_level="AUTOCOMMIT")
    db_name = f"cyberai_mig_test_{uuid.uuid4().hex[:12]}"
    assert _TEMP_DB_PATTERN.match(db_name)
    test_url = _make_isolated_db_url(PG_TEST_URL, db_name)
    prev_env = os.environ.get("DATABASE_URL")

    created = False
    try:
        with admin_engine.connect() as conn:
            conn.execute(sa.text(f'CREATE DATABASE "{db_name}"'))
            created = True
        os.environ["DATABASE_URL"] = test_url
        yield test_url
    finally:
        if prev_env is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_env
        if created and _TEMP_DB_PATTERN.match(db_name):
            with admin_engine.connect() as conn:
                conn.execute(
                    sa.text(
                        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                        "WHERE datname = :db_name AND pid <> pg_backend_pid()"
                    ),
                    {"db_name": db_name},
                )
                conn.execute(sa.text(f'DROP DATABASE IF EXISTS "{db_name}"'))
        admin_engine.dispose()


def _tenant_fks_from_catalog(conn) -> list[dict]:
    query = sa.text(
        """
        SELECT
            tc.table_name,
            tc.constraint_name,
            kcu.column_name,
            ccu.table_name AS referenced_table,
            ccu.column_name AS referenced_column,
            rc.delete_rule
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
           AND tc.table_schema = kcu.table_schema
        JOIN information_schema.constraint_column_usage ccu
            ON tc.constraint_name = ccu.constraint_name
           AND tc.table_schema = ccu.table_schema
        JOIN information_schema.referential_constraints rc
            ON tc.constraint_name = rc.constraint_name
           AND tc.table_schema = rc.constraint_schema
        WHERE tc.constraint_type = 'FOREIGN KEY'
          AND tc.table_schema = 'public'
          AND ccu.table_name = 'tenants'
        ORDER BY tc.table_name, tc.constraint_name
        """
    )
    return [dict(r._mapping) for r in conn.execute(query).fetchall()]


def test_postgresql_full_migration_cycle_and_fk_integrity(pg_temp_db: str):
    """Validate 001->007->legacy->008->FK checks->008->007->008->idempotent head."""
    cfg = _alembic_config(pg_temp_db)
    engine = sa.create_engine(pg_temp_db)

    try:
        # 1. Base -> 007
        command.upgrade(cfg, "007_phase43_multi_tenant")

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with engine.begin() as conn:
            conn.execute(
                sa.text(
                    "INSERT INTO threat_events (timestamp, threat_score, severity, action, explanation, source_ip, destination_ip, threat_type) "
                    "VALUES (:ts, 80, 'HIGH', 'ALERT', 'Legacy event', '10.0.0.1', '10.0.0.2', 'NETWORK')"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO incidents (incident_id, created_at, updated_at, first_seen, last_seen, status, severity, aggregate_score, source_ip, user_id, primary_threat_type, event_count) "
                    "VALUES ('INC-PG-LEG-1', :ts, :ts, :ts, :ts, 'OPEN', 'HIGH', 0.80, '10.0.0.1', 'legacy-u1', 'NETWORK', 1)"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO incident_notes (incident_id, author, content, created_at) "
                    "VALUES ('INC-PG-LEG-1', 'analyst@example.com', 'Legacy note', :ts)"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO soar_actions (action_id, incident_id, playbook_id, action_type, target_type, target_reference, requested_by, requested_at, status, dry_run, requires_confirmation) "
                    "VALUES ('SOAR-PG-LEG-1', 'INC-PG-LEG-1', 'pb-1', 'BLOCK_IP', 'IP', '10.0.0.1', 'analyst@example.com', :ts, 'DRY_RUN', TRUE, TRUE)"
                ),
                {"ts": now},
            )

        pre_idxs = {t: {i["name"] for i in sa.inspect(engine).get_indexes(t)} for t in SCOPED_TABLES}

        # 2. Upgrade 007 -> head (009_phase72_canonical_evidence)
        command.upgrade(cfg, "head")

        with engine.connect() as conn:
            ver = conn.execute(sa.text("SELECT version_num FROM alembic_version")).fetchall()
            assert ver == [("009_phase72_canonical_evidence",)]
            assert "canonical_evidence" in sa.inspect(engine).get_table_names()

            fks = _tenant_fks_from_catalog(conn)
            fk_map = {r["table_name"]: r for r in fks}
            for tbl in SCOPED_TABLES:
                assert tbl in fk_map, f"Missing FK to tenants on {tbl}"
                assert fk_map[tbl]["column_name"] == "tenant_id"
                assert fk_map[tbl]["referenced_column"] == "id"
                assert fk_map[tbl]["delete_rule"] == "RESTRICT"

            # 3. Legacy NULL preservation & index preservation
            for tbl in SCOPED_TABLES:
                total, non_null = conn.execute(
                    sa.text(f"SELECT COUNT(*), COUNT(tenant_id) FROM {tbl}")
                ).fetchone()
                assert total == 1 and non_null == 0

        post_idxs = {t: {i["name"] for i in sa.inspect(engine).get_indexes(t)} for t in SCOPED_TABLES}
        for tbl in SCOPED_TABLES:
            assert pre_idxs[tbl].issubset(post_idxs[tbl]), f"Lost indexes on {tbl}"

        # 4. Valid tenant & scoped inserts
        with engine.begin() as conn:
            conn.execute(
                sa.text(
                    "INSERT INTO tenants (id, name, slug, tenant_type, is_active, created_at) "
                    "VALUES ('pg-t1', 'Acme PG', 'acme-pg', 'organization', TRUE, :ts)"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO user_tenant_memberships (user_id, tenant_id, role, status, created_at) "
                    "VALUES ('pg-u1', 'pg-t1', 'owner', 'active', :ts)"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO threat_events (tenant_id, timestamp, threat_score, severity, action, explanation, source_ip, destination_ip, threat_type) "
                    "VALUES ('pg-t1', :ts, 40, 'MEDIUM', 'ALERT', 'Valid tenant event', '10.0.1.1', '10.0.1.2', 'PHISHING')"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO incidents (tenant_id, incident_id, created_at, updated_at, first_seen, last_seen, status, severity, aggregate_score, source_ip, user_id, primary_threat_type, event_count) "
                    "VALUES ('pg-t1', 'INC-PG-T1', :ts, :ts, :ts, :ts, 'OPEN', 'MEDIUM', 0.40, '10.0.1.1', 'pg-u1', 'PHISHING', 1)"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO incident_notes (tenant_id, incident_id, author, content, created_at) "
                    "VALUES ('pg-t1', 'INC-PG-T1', 'u1@acme.test', 'Tenant note', :ts)"
                ),
                {"ts": now},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO soar_actions (tenant_id, action_id, incident_id, playbook_id, action_type, target_type, target_reference, requested_by, requested_at, status, dry_run, requires_confirmation) "
                    "VALUES ('pg-t1', 'SOAR-PG-T1', 'INC-PG-T1', 'pb-1', 'BLOCK_IP', 'IP', '10.0.1.1', 'u1@acme.test', :ts, 'DRY_RUN', TRUE, TRUE)"
                ),
                {"ts": now},
            )

        # 5. Invalid non-null tenant_id rejected on all 4 scoped tables
        invalid_sqls = {
            "threat_events": "INSERT INTO threat_events (tenant_id, threat_score, severity) VALUES ('invalid-t', 10, 'LOW')",
            "incidents": "INSERT INTO incidents (tenant_id, incident_id, status, severity, aggregate_score) VALUES ('invalid-t', 'INC-PG-BAD', 'OPEN', 'LOW', 0.1)",
            "incident_notes": "INSERT INTO incident_notes (tenant_id, incident_id, author, content) VALUES ('invalid-t', 'INC-PG-T1', 'a', 'b')",
            "soar_actions": "INSERT INTO soar_actions (tenant_id, action_id, incident_id, playbook_id, action_type, requested_by, requested_at, status, dry_run, requires_confirmation) VALUES ('invalid-t', 'SOAR-PG-BAD', 'INC-PG-T1', 'pb-1', 'BLOCK_IP', 'u1', NOW(), 'DRY_RUN', TRUE, TRUE)",
        }
        for tbl, sql in invalid_sqls.items():
            with pytest.raises(sa.exc.IntegrityError):
                with engine.begin() as conn:
                    conn.execute(sa.text(sql))

        # 6. Deleting referenced tenant rejected (ON DELETE RESTRICT)
        with pytest.raises(sa.exc.IntegrityError):
            with engine.begin() as conn:
                conn.execute(sa.text("DELETE FROM tenants WHERE id = 'pg-t1'"))

        # 7. Downgrade 008 -> 007 removes the 4 FKs while keeping all rows
        command.downgrade(cfg, "007_phase43_multi_tenant")
        with engine.connect() as conn:
            fks_after = {r["table_name"] for r in _tenant_fks_from_catalog(conn)}
            for tbl in SCOPED_TABLES:
                assert tbl not in fks_after
                assert conn.execute(sa.text(f"SELECT COUNT(*) FROM {tbl}")).scalar() == 2

        # 8. Re-upgrade 007 -> head (009_phase72_canonical_evidence) and idempotent re-run
        command.upgrade(cfg, "head")
        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            ver = conn.execute(sa.text("SELECT version_num FROM alembic_version")).fetchall()
            assert ver == [("009_phase72_canonical_evidence",)]
            assert "canonical_evidence" in sa.inspect(engine).get_table_names()
            fks_reup = {r["table_name"] for r in _tenant_fks_from_catalog(conn)}
            for tbl in SCOPED_TABLES:
                assert tbl in fks_reup
                total, non_null = conn.execute(
                    sa.text(f"SELECT COUNT(*), COUNT(tenant_id) FROM {tbl}")
                ).fetchone()
                assert total == 2 and non_null == 1
    finally:
        engine.dispose()
