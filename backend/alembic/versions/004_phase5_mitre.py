"""phase 5.1 mitre attack enrichment persistence

Revision ID: 004_phase5_mitre
Revises: 003_phase3d4
Create Date: 2026-08-13 18:30:00.000000

Phase 5.1 MITRE ATT&CK Framework Mapping Schema Update

Adds:
- incidents.attack_techniques JSON column
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '004_phase5_mitre'
down_revision: Union[str, None] = '003_phase3d4'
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


def upgrade() -> None:
    if table_exists('incidents') and not column_exists('incidents', 'attack_techniques'):
        op.add_column('incidents', sa.Column('attack_techniques', sa.JSON(), nullable=True))


def downgrade() -> None:
    if table_exists('incidents') and column_exists('incidents', 'attack_techniques'):
        op.drop_column('incidents', 'attack_techniques')
