"""phase 3d.2 incident management

Revision ID: 002_phase3d2
Revises: 001_initial
Create Date: 2026-08-12 10:00:00.000000

Phase 3D.1 + Phase 3D.2 Incident Management Database Schema

Adds:
- incidents table (Phase 3D.1)
- incident_notes table (Phase 3D.2)
- threat_events.incident_id column (Phase 3D.1)
- threat_events.fingerprint column (Phase 3D.2)
- incidents.assigned_to column (Phase 3D.2)
- Required indexes for efficient queries
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision: str = '002_phase3d2'
down_revision: Union[str, None] = '001_initial'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def table_exists(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return name in inspector.get_table_names()


def column_exists(table_name: str, column_name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = [col['name'] for col in inspector.get_columns(table_name)]
    return column_name in columns


def index_exists(index_name: str, table_name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_indexes = [idx['name'] for idx in inspector.get_indexes(table_name)]
    return index_name in existing_indexes


def upgrade() -> None:
    # 1. Add incident_id column to threat_events (Phase 3D.1)
    if table_exists('threat_events') and not column_exists('threat_events', 'incident_id'):
        op.add_column('threat_events', sa.Column('incident_id', sa.String(), nullable=True))
        op.create_index('ix_threat_events_incident_id', 'threat_events', ['incident_id'], unique=False)
    
    # 2. Add fingerprint column to threat_events (Phase 3D.2)
    if table_exists('threat_events') and not column_exists('threat_events', 'fingerprint'):
        op.add_column('threat_events', sa.Column('fingerprint', sa.String(), nullable=True))
        op.create_index('ix_threat_events_fingerprint', 'threat_events', ['fingerprint'], unique=False)
    
    # 3. Create incidents table (Phase 3D.1)
    if not table_exists('incidents'):
        op.create_table(
            'incidents',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('incident_id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.Column('first_seen', sa.DateTime(), nullable=True),
            sa.Column('last_seen', sa.DateTime(), nullable=True),
            sa.Column('status', sa.String(), nullable=True),
            sa.Column('severity', sa.String(), nullable=True),
            sa.Column('aggregate_score', sa.Float(), nullable=True),
            sa.Column('confidence', sa.Float(), nullable=True),
            sa.Column('source_ip', sa.String(), nullable=True),
            sa.Column('user_id', sa.String(), nullable=True),
            sa.Column('assigned_to', sa.String(), nullable=True),  # Phase 3D.2
            sa.Column('primary_threat_type', sa.String(), nullable=True),
            sa.Column('event_count', sa.Integer(), nullable=True),
            sa.Column('correlation_reason', sa.Text(), nullable=True),
            sa.Column('summary', sa.Text(), nullable=True),
            sa.Column('evidence_hash', sa.String(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_incidents_id', 'incidents', ['id'], unique=False)
        op.create_index('ix_incidents_incident_id', 'incidents', ['incident_id'], unique=True)
        op.create_index('ix_incidents_created_at', 'incidents', ['created_at'], unique=False)
        op.create_index('ix_incidents_updated_at', 'incidents', ['updated_at'], unique=False)
        op.create_index('ix_incidents_first_seen', 'incidents', ['first_seen'], unique=False)
        op.create_index('ix_incidents_last_seen', 'incidents', ['last_seen'], unique=False)
        op.create_index('ix_incidents_status', 'incidents', ['status'], unique=False)
        op.create_index('ix_incidents_severity', 'incidents', ['severity'], unique=False)
        op.create_index('ix_incidents_aggregate_score', 'incidents', ['aggregate_score'], unique=False)
        op.create_index('ix_incidents_source_ip', 'incidents', ['source_ip'], unique=False)
        op.create_index('ix_incidents_user_id', 'incidents', ['user_id'], unique=False)
        op.create_index('ix_incidents_assigned_to', 'incidents', ['assigned_to'], unique=False)
        op.create_index('ix_incidents_primary_threat_type', 'incidents', ['primary_threat_type'], unique=False)
        op.create_index('ix_incidents_event_count', 'incidents', ['event_count'], unique=False)
        op.create_index('ix_incidents_evidence_hash', 'incidents', ['evidence_hash'], unique=False)
        
        # Composite indexes
        op.create_index('ix_incident_source_last_seen', 'incidents', ['source_ip', 'last_seen'], unique=False)
        op.create_index('ix_incident_user_last_seen', 'incidents', ['user_id', 'last_seen'], unique=False)
        op.create_index('ix_incident_status_last_seen', 'incidents', ['status', 'last_seen'], unique=False)
        op.create_index('ix_incident_assigned_last_seen', 'incidents', ['assigned_to', 'last_seen'], unique=False)
    
    # 4. Add assigned_to column to incidents if table exists but column doesn't (Phase 3D.2)
    if table_exists('incidents') and not column_exists('incidents', 'assigned_to'):
        op.add_column('incidents', sa.Column('assigned_to', sa.String(), nullable=True))
        op.create_index('ix_incidents_assigned_to', 'incidents', ['assigned_to'], unique=False)
        if not index_exists('ix_incident_assigned_last_seen', 'incidents'):
            op.create_index('ix_incident_assigned_last_seen', 'incidents', ['assigned_to', 'last_seen'], unique=False)
    
    # 5. Create incident_notes table (Phase 3D.2)
    if not table_exists('incident_notes'):
        op.create_table(
            'incident_notes',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('incident_id', sa.String(), nullable=True),
            sa.Column('author', sa.String(), nullable=True),
            sa.Column('content', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_incident_notes_id', 'incident_notes', ['id'], unique=False)
        op.create_index('ix_incident_notes_incident_id', 'incident_notes', ['incident_id'], unique=False)
        op.create_index('ix_incident_notes_author', 'incident_notes', ['author'], unique=False)
        op.create_index('ix_incident_notes_created_at', 'incident_notes', ['created_at'], unique=False)
        op.create_index('ix_incident_notes_incident_created', 'incident_notes', ['incident_id', 'created_at'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse order of creation
    if table_exists('incident_notes'):
        op.drop_table('incident_notes')
    
    if table_exists('incidents'):
        op.drop_table('incidents')
    
    # Drop columns from threat_events
    if table_exists('threat_events'):
        if column_exists('threat_events', 'fingerprint'):
            op.drop_index('ix_threat_events_fingerprint', table_name='threat_events')
            op.drop_column('threat_events', 'fingerprint')
        
        if column_exists('threat_events', 'incident_id'):
            op.drop_index('ix_threat_events_incident_id', table_name='threat_events')
            op.drop_column('threat_events', 'incident_id')
