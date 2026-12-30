"""Add tenant_id column to audit_logs with metadata JSON backfill.

Revision ID: 010_auditlog_tenant_id
Revises: 009_phase72_canonical_evidence
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa


revision = "010_auditlog_tenant_id"
down_revision = "009_phase72_canonical_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {c["name"] for c in inspector.get_columns("audit_logs")}
    if "tenant_id" not in columns:
        op.add_column("audit_logs", sa.Column("tenant_id", sa.String(), nullable=True))
    existing_indexes = {i["name"] for i in inspector.get_indexes("audit_logs")}
    if "ix_audit_logs_tenant_id" not in existing_indexes:
        op.create_index("ix_audit_logs_tenant_id", "audit_logs", ["tenant_id"])

    # Backfill tenant_id from the tenant_id key embedded in the metadata JSON
    # by TenantAwareAuditService (dialect-aware extraction).
    dialect = bind.dialect.name
    if dialect == "postgresql":
        op.execute(
            "UPDATE audit_logs SET tenant_id = metadata->>'tenant_id' "
            "WHERE tenant_id IS NULL AND metadata->>'tenant_id' IS NOT NULL"
        )
    elif dialect == "sqlite":
        op.execute(
            "UPDATE audit_logs SET tenant_id = json_extract(metadata, '$.tenant_id') "
            "WHERE tenant_id IS NULL AND json_extract(metadata, '$.tenant_id') IS NOT NULL"
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_indexes = {i["name"] for i in inspector.get_indexes("audit_logs")}
    if "ix_audit_logs_tenant_id" in existing_indexes:
        op.drop_index("ix_audit_logs_tenant_id", table_name="audit_logs")
    columns = {c["name"] for c in inspector.get_columns("audit_logs")}
    if "tenant_id" in columns:
        op.drop_column("audit_logs", "tenant_id")
