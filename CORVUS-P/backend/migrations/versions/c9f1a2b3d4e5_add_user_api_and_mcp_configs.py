"""Add user_api_configs and mcp_server_configs tables

Revision ID: c9f1a2b3d4e5
Revises: b0fd2c803c7a
Create Date: 2026-12-20 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c9f1a2b3d4e5'
down_revision: Union[str, None] = 'b0fd2c803c7a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_api_configs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('url', sa.String(length=1024), nullable=False),
        sa.Column('api_key', sa.String(), nullable=True),
        sa.Column('auth_header', sa.String(length=120), nullable=True),
        sa.Column('auth_prefix', sa.String(length=40), nullable=True),
        sa.Column('headers', sa.JSON(), nullable=True),
        sa.Column('model', sa.String(length=200), nullable=True),
        sa.Column('body_template', sa.JSON(), nullable=True),
        sa.Column('response_path', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_user_api_configs_user_id', 'user_api_configs', ['user_id'], unique=False)

    op.create_table(
        'mcp_server_configs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('url', sa.String(length=1024), nullable=False),
        sa.Column('headers', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_mcp_server_configs_user_id', 'mcp_server_configs', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_mcp_server_configs_user_id', table_name='mcp_server_configs')
    op.drop_table('mcp_server_configs')
    op.drop_index('ix_user_api_configs_user_id', table_name='user_api_configs')
    op.drop_table('user_api_configs')
