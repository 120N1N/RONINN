"""Add deep_validate_logs table

Revision ID: b0fd2c803c7a
Revises: 01d20baa4095
Create Date: 2026-06-17 01:33:27.760193
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b0fd2c803c7a'
down_revision: Union[str, None] = '01d20baa4095'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'deep_validate_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('target', sa.String(length=255), nullable=True),
        sa.Column('endpoint', sa.String(length=512), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('deep_validate_logs')
