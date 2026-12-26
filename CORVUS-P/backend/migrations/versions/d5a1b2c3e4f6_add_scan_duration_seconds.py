"""Add scans.duration_seconds (measured scan execution duration)

Revision ID: d5a1b2c3e4f6
Revises: c9f1a2b3d4e5
Create Date: 2026-12-26 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'd5a1b2c3e4f6'
down_revision: Union[str, None] = 'c9f1a2b3d4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column('scans', sa.Column('duration_seconds', sa.Float(), nullable=True))

def downgrade() -> None:
    op.drop_column('scans', 'duration_seconds')
