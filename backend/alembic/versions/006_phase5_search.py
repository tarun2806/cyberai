"""phase 5.4 advanced incident search supporting indexes

Revision ID: 006_phase5_search
Revises: 005_phase5_soar
Create Date: 2026-08-13 21:30:00.000000

Phase 5.4 Advanced Incident Search & Forensic Export Schema Update

Adds ONLY the indexes required by the Phase 5.4 search query patterns:
- incidents.primary_threat_type (currently unindexed, used by exact filters + q)
- incidents.first_seen / last_seen already indexed; composite ordering index
  (created_at DESC, incident_id DESC) added for deterministic pagination.
- threat_events.destination_ip (used by q + exact destination_ip filter)

No new tables or columns. Existing indexes remain untouched. Index creation is
guarded to be idempotent so the migration can be re-run safely on SQLite.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '006_phase5_search'
down_revision: Union[str, None] = '005_phase5_soar'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def index_exists(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = {idx["name"] for idx in inspector.get_indexes('incidents')} | {
        idx["name"] for idx in inspector.get_indexes('threat_events')
    }
    return name in existing


def upgrade() -> None:
    # Exact-filter support: primary_threat_type is queried by exact match and free-text q.
    if not index_exists('ix_incidents_primary_threat_type'):
        op.create_index(
            'ix_incidents_primary_threat_type',
            'incidents',
            ['primary_threat_type'],
        )

    # Deterministic pagination stable sort: created_at DESC, incident_id DESC.
    if not index_exists('ix_incidents_created_id'):
        op.create_index(
            'ix_incidents_created_id',
            'incidents',
            ['created_at', 'incident_id'],
        )

    # Threat event destination_ip is used by exact destination_ip filter and q search.
    if not index_exists('ix_threat_events_destination_ip'):
        op.create_index(
            'ix_threat_events_destination_ip',
            'threat_events',
            ['destination_ip'],
        )


def downgrade() -> None:
    if index_exists('ix_incidents_primary_threat_type'):
        op.drop_index('ix_incidents_primary_threat_type', table_name='incidents')
    if index_exists('ix_incidents_created_id'):
        op.drop_index('ix_incidents_created_id', table_name='incidents')
    if index_exists('ix_threat_events_destination_ip'):
        op.drop_index('ix_threat_events_destination_ip', table_name='threat_events')
