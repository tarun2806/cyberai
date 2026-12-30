"""Add ON DELETE RESTRICT foreign key on audit_logs.tenant_id -> tenants.id.

Preserves NULL legacy rows (never assigns fake default tenants). Aborts cleanly
if orphaned non-NULL tenant_id values exist so historical data is never silently rewritten.

Revision ID: 012_auditlog_tenant_fk
Revises: 011_attestation_payload
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa


revision = "012_auditlog_tenant_fk"
down_revision = "011_attestation_payload"
branch_labels = None
depends_on = None

FK_NAME = "fk_audit_logs_tenant_id_tenants"


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_fks = {fk["name"] for fk in inspector.get_foreign_keys("audit_logs")}
    if FK_NAME in existing_fks:
        return

    # Fail explicitly rather than rewriting orphaned historical references.
    orphans = bind.execute(
        sa.text(
            "SELECT COUNT(*) FROM audit_logs a "
            "WHERE a.tenant_id IS NOT NULL "
            "AND NOT EXISTS (SELECT 1 FROM tenants t WHERE t.id = a.tenant_id)"
        )
    ).scalar()
    if orphans and int(orphans) > 0:
        raise RuntimeError(
            f"Cannot add {FK_NAME}: found {orphans} audit_logs rows with unknown tenant_id."
        )

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("audit_logs") as batch_op:
            batch_op.create_foreign_key(
                FK_NAME, "tenants", ["tenant_id"], ["id"], ondelete="RESTRICT"
            )
    else:
        op.create_foreign_key(
            FK_NAME, "audit_logs", "tenants", ["tenant_id"], ["id"], ondelete="RESTRICT"
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_fks = {fk["name"] for fk in inspector.get_foreign_keys("audit_logs")}
    if FK_NAME not in existing_fks:
        return

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("audit_logs") as batch_op:
            batch_op.drop_constraint(FK_NAME, type_="foreignkey")
    else:
        op.drop_constraint(FK_NAME, "audit_logs", type_="foreignkey")
