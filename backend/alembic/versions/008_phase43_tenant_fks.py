"""phase 4.3.1.1 enforce tenant_id foreign keys on scoped tables

Revision ID: 008_phase43_tenant_fks
Revises: 007_phase43_multi_tenant
Create Date: 2026-12-28 07:05:00.000000

Adds explicit FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE RESTRICT
constraints to threat_events, incidents, incident_notes, and soar_actions.
Preserves nullable tenant_id for unresolved legacy records (no default tenant,
no reassignment). Uses batch_alter_table for SQLite compatibility.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "008_phase43_tenant_fks"
down_revision: Union[str, None] = "007_phase43_multi_tenant"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_SCOPED_TABLES = ("threat_events", "incidents", "incident_notes", "soar_actions")


def _fk_name(table: str) -> str:
    return f"fk_{table}_tenant_id_tenants"


def _has_tenant_fk(table: str) -> bool:
    insp = sa.inspect(op.get_bind())
    if table not in insp.get_table_names():
        return False
    for fk in insp.get_foreign_keys(table):
        if fk.get("constrained_columns") == ["tenant_id"] and fk.get("referred_table") == "tenants":
            return True
    return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())
    if "tenants" not in tables:
        raise RuntimeError("tenants table must exist before applying migration 008_phase43_tenant_fks")

    for tbl in _SCOPED_TABLES:
        if tbl not in tables:
            continue
        if _has_tenant_fk(tbl):
            continue
        with op.batch_alter_table(tbl) as batch_op:
            batch_op.create_foreign_key(
                _fk_name(tbl),
                "tenants",
                ["tenant_id"],
                ["id"],
                ondelete="RESTRICT",
            )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())

    for tbl in _SCOPED_TABLES:
        if tbl not in tables:
            continue
        matching_names = [
            fk.get("name")
            for fk in insp.get_foreign_keys(tbl)
            if fk.get("constrained_columns") == ["tenant_id"] and fk.get("referred_table") == "tenants"
        ]
        if not matching_names:
            continue
        with op.batch_alter_table(tbl) as batch_op:
            for name in matching_names:
                batch_op.drop_constraint(name or _fk_name(tbl), type_="foreignkey")
