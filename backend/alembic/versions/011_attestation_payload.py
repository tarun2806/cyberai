"""Add attestation_payload JSON column to threat_events.

Stores the exact canonical payload covered by attestation_signature so the
verify endpoint can independently recompute the HMAC without trusting the
client-supplied fields.

Revision ID: 011_attestation_payload
Revises: 010_auditlog_tenant_id
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa


revision = "011_attestation_payload"
down_revision = "010_auditlog_tenant_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {c["name"] for c in inspector.get_columns("threat_events")}
    if "attestation_payload" not in columns:
        op.add_column("threat_events", sa.Column("attestation_payload", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {c["name"] for c in inspector.get_columns("threat_events")}
    if "attestation_payload" in columns:
        op.drop_column("threat_events", "attestation_payload")
