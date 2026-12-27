"""initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2026-01-12 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def table_exists(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return name in inspector.get_table_names()


def upgrade() -> None:
    # 1. threat_events
    if not table_exists('threat_events'):
        op.create_table(
            'threat_events',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('timestamp', sa.DateTime(), nullable=True),
            sa.Column('threat_score', sa.Integer(), nullable=True),
            sa.Column('severity', sa.String(), nullable=True),
            sa.Column('action', sa.String(), nullable=True),
            sa.Column('explanation', sa.Text(), nullable=True),
            sa.Column('source_ip', sa.String(), nullable=True),
            sa.Column('destination_ip', sa.String(), nullable=True),
            sa.Column('threat_type', sa.String(), nullable=True),
            sa.Column('confidence', sa.Float(), nullable=True),
            sa.Column('temporal_risk', sa.String(), nullable=True),
            sa.Column('initiated_by_user', sa.String(), nullable=True),
            sa.Column('initiated_by_role', sa.String(), nullable=True),
            sa.Column('explanation_type', sa.String(), nullable=True),
            sa.Column('model_versions_used', sa.JSON(), nullable=True),
            sa.Column('endpoint_used', sa.String(), nullable=True),
            sa.Column('request_id', sa.String(), nullable=True),
            sa.Column('individual_scores', sa.JSON(), nullable=True),
            sa.Column('temporal_data', sa.JSON(), nullable=True),
            sa.Column('agent_decision', sa.JSON(), nullable=True),
            sa.Column('response_action', sa.JSON(), nullable=True),
            sa.Column('raw_features', sa.JSON(), nullable=True),
            sa.Column('previous_hash', sa.String(), nullable=True),
            sa.Column('event_hash', sa.String(), nullable=True),
            sa.Column('decision_source', sa.String(), nullable=True, server_default='AI'),
            sa.Column('decision_owner_id', sa.String(), nullable=True),
            sa.Column('decision_timestamp', sa.DateTime(), nullable=True),
            sa.Column('attestation_signature', sa.String(), nullable=True),
            sa.Column('policy_snapshot', sa.JSON(), nullable=True),
            sa.Column('ai_confidence', sa.Float(), nullable=True),
            sa.Column('human_confidence', sa.Float(), nullable=True),
            sa.Column('confidence_basis', sa.JSON(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_threat_events_id', 'threat_events', ['id'], unique=False)
        op.create_index('ix_threat_events_timestamp', 'threat_events', ['timestamp'], unique=False)
        op.create_index('ix_threat_events_threat_score', 'threat_events', ['threat_score'], unique=False)
        op.create_index('ix_threat_events_severity', 'threat_events', ['severity'], unique=False)
        op.create_index('ix_threat_events_source_ip', 'threat_events', ['source_ip'], unique=False)
        op.create_index('ix_threat_events_initiated_by_user', 'threat_events', ['initiated_by_user'], unique=False)
        op.create_index('ix_threat_events_initiated_by_role', 'threat_events', ['initiated_by_role'], unique=False)
        op.create_index('ix_threat_events_request_id', 'threat_events', ['request_id'], unique=False)
        op.create_index('ix_threat_events_previous_hash', 'threat_events', ['previous_hash'], unique=False)
        op.create_index('ix_threat_events_event_hash', 'threat_events', ['event_hash'], unique=False)

    # 2. decision_outcomes
    if not table_exists('decision_outcomes'):
        op.create_table(
            'decision_outcomes',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('event_id', sa.Integer(), nullable=True),
            sa.Column('outcome', sa.String(), nullable=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('resolved_at', sa.DateTime(), nullable=True),
            sa.Column('time_to_resolution', sa.Integer(), nullable=True),
            sa.Column('user_id', sa.String(), nullable=True),
            sa.ForeignKeyConstraint(['event_id'], ['threat_events.id'], ),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_decision_outcomes_id', 'decision_outcomes', ['id'], unique=False)
        op.create_index('ix_decision_outcomes_event_id', 'decision_outcomes', ['event_id'], unique=False)

    # 3. user_preferences
    if not table_exists('user_preferences'):
        op.create_table(
            'user_preferences',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('user_id', sa.String(), nullable=True),
            sa.Column('display_name', sa.String(), nullable=True),
            sa.Column('phone', sa.String(), nullable=True),
            sa.Column('organization', sa.String(), nullable=True),
            sa.Column('email_alerts', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('push_notifications', sa.Boolean(), nullable=True, server_default='0'),
            sa.Column('threat_alerts', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('weekly_report', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('two_factor_enabled', sa.Boolean(), nullable=True, server_default='0'),
            sa.Column('session_timeout', sa.Integer(), nullable=True, server_default='3600'),
            sa.Column('login_alerts', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_user_preferences_id', 'user_preferences', ['id'], unique=False)
        op.create_index('ix_user_preferences_user_id', 'user_preferences', ['user_id'], unique=True)

    # 4. audit_logs
    if not table_exists('audit_logs'):
        op.create_table(
            'audit_logs',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('user_id', sa.String(), nullable=True),
            sa.Column('user_email', sa.String(), nullable=True),
            sa.Column('action', sa.String(), nullable=True),
            sa.Column('resource', sa.String(), nullable=True),
            sa.Column('ip_address', sa.String(), nullable=True),
            sa.Column('user_agent', sa.String(), nullable=True),
            sa.Column('success', sa.Boolean(), nullable=True),
            sa.Column('metadata', sa.JSON(), nullable=True),
            sa.Column('timestamp', sa.DateTime(), nullable=True),
            sa.Column('previous_hash', sa.String(), nullable=True),
            sa.Column('entry_hash', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_audit_logs_id', 'audit_logs', ['id'], unique=False)
        op.create_index('ix_audit_logs_user_id', 'audit_logs', ['user_id'], unique=False)
        op.create_index('ix_audit_logs_action', 'audit_logs', ['action'], unique=False)
        op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'], unique=False)
        op.create_index('ix_audit_logs_previous_hash', 'audit_logs', ['previous_hash'], unique=False)
        op.create_index('ix_audit_logs_entry_hash', 'audit_logs', ['entry_hash'], unique=False)

    # 5. Handle sessions table cleanup or renaming
    if table_exists('sessions') and not table_exists('user_sessions'):
        op.rename_table('sessions', 'user_sessions')

    if table_exists('sessions'):
        op.drop_table('sessions')

    # Create user_sessions if not existing
    if not table_exists('user_sessions'):
        op.create_table(
            'user_sessions',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('session_id', sa.String(), nullable=True),
            sa.Column('user_id', sa.String(), nullable=True),
            sa.Column('ip_address', sa.String(), nullable=True),
            sa.Column('user_agent', sa.String(), nullable=True),
            sa.Column('last_activity', sa.DateTime(), nullable=True),
            sa.Column('expires_at', sa.DateTime(), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=True, server_default='1'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_user_sessions_id', 'user_sessions', ['id'], unique=False)
        op.create_index('ix_user_sessions_session_id', 'user_sessions', ['session_id'], unique=True)
        op.create_index('ix_user_sessions_user_id', 'user_sessions', ['user_id'], unique=False)

    # 6. attack_chains
    if not table_exists('attack_chains'):
        op.create_table(
            'attack_chains',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('source_ip', sa.String(), nullable=True),
            sa.Column('user_id', sa.String(), nullable=True),
            sa.Column('narrative', sa.Text(), nullable=True),
            sa.Column('chain_data', sa.JSON(), nullable=True),
            sa.Column('confidence', sa.Float(), nullable=True),
            sa.Column('timestamp', sa.DateTime(), nullable=True),
            sa.Column('status', sa.String(), nullable=True),
            sa.Column('chain_hash', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_attack_chains_id', 'attack_chains', ['id'], unique=False)
        op.create_index('ix_attack_chains_source_ip', 'attack_chains', ['source_ip'], unique=False)
        op.create_index('ix_attack_chains_user_id', 'attack_chains', ['user_id'], unique=False)
        op.create_index('ix_attack_chains_timestamp', 'attack_chains', ['timestamp'], unique=False)
        op.create_index('ix_attack_chains_chain_hash', 'attack_chains', ['chain_hash'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse order if they exist
    tables = [
        'attack_chains',
        'user_sessions',
        'audit_logs',
        'user_preferences',
        'decision_outcomes',
        'threat_events'
    ]
    for table in tables:
        if table_exists(table):
            op.drop_table(table)
