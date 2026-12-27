"""phase 5.3 soar containment actions persistence

Revision ID: 005_phase5_soar
Revises: 004_phase5_mitre
Create Date: 2026-08-13 20:30:00.000000

Phase 5.3 SOAR Containment Playbooks Schema Update

Adds:
- soar_actions table with action_id, incident_id, playbook_id, target_reference, status, dry_run, idempotency_key, and indexes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '005_phase5_soar'
down_revision: Union[str, None] = '004_phase5_mitre'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def table_exists(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return name in inspector.get_table_names()


def upgrade() -> None:
    if not table_exists('soar_actions'):
        op.create_table(
            'soar_actions',
            sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
            sa.Column('action_id', sa.String(), nullable=False, unique=True),
            sa.Column('incident_id', sa.String(), nullable=False),
            sa.Column('playbook_id', sa.String(), nullable=False),
            sa.Column('action_type', sa.String(), nullable=False),
            sa.Column('target_type', sa.String(), nullable=True),
            sa.Column('target_reference', sa.String(), nullable=True),
            sa.Column('requested_by', sa.String(), nullable=False),
            sa.Column('requested_at', sa.DateTime(), nullable=False),
            sa.Column('status', sa.String(), nullable=False),
            sa.Column('dry_run', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('requires_confirmation', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('confirmation_token', sa.String(), nullable=True),
            sa.Column('started_at', sa.DateTime(), nullable=True),
            sa.Column('completed_at', sa.DateTime(), nullable=True),
            sa.Column('result', sa.JSON(), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('idempotency_key', sa.String(), nullable=True, unique=True),
        )
        op.create_index('ix_soar_actions_action_id', 'soar_actions', ['action_id'], unique=True)
        op.create_index('ix_soar_actions_incident_id', 'soar_actions', ['incident_id'])
        op.create_index('ix_soar_actions_playbook_id', 'soar_actions', ['playbook_id'])
        op.create_index('ix_soar_actions_status', 'soar_actions', ['status'])
        op.create_index('ix_soar_actions_requested_by', 'soar_actions', ['requested_by'])
        op.create_index('ix_soar_actions_requested_at', 'soar_actions', ['requested_at'])
        op.create_index('ix_soar_actions_idempotency_key', 'soar_actions', ['idempotency_key'], unique=True)
        op.create_index('ix_soar_incident_requested', 'soar_actions', ['incident_id', 'requested_at'])
        op.create_index('ix_soar_playbook_status', 'soar_actions', ['playbook_id', 'status'])


def downgrade() -> None:
    if table_exists('soar_actions'):
        op.drop_table('soar_actions')
