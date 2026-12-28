"""Phase 7.2: Add canonical_evidence table with strict tenant FK and indexes.

Revision ID: 009_phase72_canonical_evidence
Revises: 008_phase43_tenant_fks
Create Date: 2026-12-28
"""
from alembic import op
import sqlalchemy as sa


revision = "009_phase72_canonical_evidence"
down_revision = "008_phase43_tenant_fks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "canonical_evidence" in inspector.get_table_names():
        return

    op.create_table(
        "canonical_evidence",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("schema_version", sa.String(), nullable=False, server_default="1.0"),
        sa.Column("tenant_id", sa.String(), nullable=False),
        sa.Column("incident_id", sa.String(), nullable=True),
        sa.Column("source_module", sa.String(), nullable=False),
        sa.Column("source_type", sa.String(), nullable=False, server_default="model_prediction"),
        sa.Column("analysis_status", sa.String(), nullable=False),
        sa.Column("entity_type", sa.String(), nullable=True),
        sa.Column("entity_reference", sa.String(), nullable=True),
        sa.Column("verdict", sa.String(), nullable=True),
        sa.Column("severity", sa.String(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("model_name", sa.String(), nullable=True),
        sa.Column("model_version", sa.String(), nullable=True),
        sa.Column("feature_contract_version", sa.String(), nullable=True),
        sa.Column("indicators", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_canonical_evidence_tenant_id",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_evidence_id", "canonical_evidence", ["id"])
    op.create_index("ix_canonical_evidence_tenant_id", "canonical_evidence", ["tenant_id"])
    op.create_index("ix_canonical_evidence_incident_id", "canonical_evidence", ["incident_id"])
    op.create_index("ix_canonical_evidence_source_module", "canonical_evidence", ["source_module"])
    op.create_index("ix_canonical_evidence_analysis_status", "canonical_evidence", ["analysis_status"])
    op.create_index("ix_canonical_evidence_entity_reference", "canonical_evidence", ["entity_reference"])
    op.create_index("ix_canonical_evidence_severity", "canonical_evidence", ["severity"])
    op.create_index("ix_canonical_evidence_observed_at", "canonical_evidence", ["observed_at"])
    op.create_index("ix_canonical_evidence_created_at", "canonical_evidence", ["created_at"])
    op.create_index(
        "ix_canonical_evidence_tenant_observed",
        "canonical_evidence",
        ["tenant_id", "observed_at"],
    )
    op.create_index(
        "ix_canonical_evidence_tenant_incident",
        "canonical_evidence",
        ["tenant_id", "incident_id"],
    )
    op.create_index(
        "ix_canonical_evidence_tenant_module",
        "canonical_evidence",
        ["tenant_id", "source_module"],
    )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "canonical_evidence" not in inspector.get_table_names():
        return
    op.drop_index("ix_canonical_evidence_tenant_module", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_tenant_incident", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_tenant_observed", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_created_at", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_observed_at", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_severity", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_entity_reference", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_analysis_status", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_source_module", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_incident_id", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_tenant_id", table_name="canonical_evidence")
    op.drop_index("ix_canonical_evidence_id", table_name="canonical_evidence")
    op.drop_table("canonical_evidence")
