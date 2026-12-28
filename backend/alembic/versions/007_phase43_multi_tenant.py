"""phase 4.3 multi-tenant foundation (tenants, memberships, nullable tenant_id FKs)

Revision ID: 007_phase43_multi_tenant
Revises: 006_phase5_search
Create Date: 2026-12-28 07:00:00.000000

Adds tenants and user_tenant_memberships tables plus nullable tenant_id columns
on customer-owned tables (threat_events, incidents, incident_notes, soar_actions).
Existing legacy rows keep tenant_id = NULL (no fake default tenant).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "007_phase43_multi_tenant"
down_revision: Union[str, None] = "006_phase5_search"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_SCOPED_TABLES = ("threat_events", "incidents", "incident_notes", "soar_actions")


def _table_exists(name: str) -> bool:
    return name in sa.inspect(op.get_bind()).get_table_names()


def _column_exists(table: str, col: str) -> bool:
    return col in {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    if not _table_exists("tenants"):
        op.create_table(
            "tenants",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("slug", sa.String(), nullable=False, unique=True),
            sa.Column("tenant_type", sa.String(), nullable=False, server_default="personal"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_tenants_slug", "tenants", ["slug"], unique=True)
        op.create_index("ix_tenants_is_active", "tenants", ["is_active"])

    if not _table_exists("user_tenant_memberships"):
        op.create_table(
            "user_tenant_memberships",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.String(), nullable=False),
            sa.Column("tenant_id", sa.String(), sa.ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("role", sa.String(), nullable=False, server_default="viewer"),
            sa.Column("status", sa.String(), nullable=False, server_default="active"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("user_id", "tenant_id", name="uq_user_tenant_membership"),
        )
        op.create_index("ix_user_tenant_memberships_user_id", "user_tenant_memberships", ["user_id"])
        op.create_index("ix_user_tenant_memberships_tenant_id", "user_tenant_memberships", ["tenant_id"])
        op.create_index("ix_membership_user_status", "user_tenant_memberships", ["user_id", "status"])

    for tbl in _SCOPED_TABLES:
        if _table_exists(tbl) and not _column_exists(tbl, "tenant_id"):
            op.add_column(tbl, sa.Column("tenant_id", sa.String(), nullable=True))
            op.create_index(f"ix_{tbl}_tenant_id", tbl, ["tenant_id"])


def downgrade() -> None:
    for tbl in _SCOPED_TABLES:
        if _table_exists(tbl) and _column_exists(tbl, "tenant_id"):
            op.drop_index(f"ix_{tbl}_tenant_id", table_name=tbl)
            op.drop_column(tbl, "tenant_id")
    if _table_exists("user_tenant_memberships"):
        op.drop_table("user_tenant_memberships")
    if _table_exists("tenants"):
        op.drop_table("tenants")
