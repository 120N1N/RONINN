"""Baseline schema: users, scans, fingerprints, LLM API keys, datasets, trained models

Revision ID: 01d20baa4095
Revises:
Create Date: 2026-05-26 11:08:15.216097
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '01d20baa4095'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('username', sa.String(), nullable=True),
        sa.Column('email', sa.String(), nullable=True),
        sa.Column('first_name', sa.String(), nullable=True),
        sa.Column('last_name', sa.String(), nullable=True),
        sa.Column('photo_url', sa.String(), nullable=True),
        sa.Column('hashed_password', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_users_username', 'users', ['username'], unique=True)
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    op.create_table(
        'scans',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('target', sa.String(), nullable=True),
        sa.Column('target_hash', sa.String(), nullable=True),
        sa.Column('mode', sa.String(), nullable=True),
        sa.Column('config_snapshot', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(), nullable=True),
        sa.Column('progress', sa.Integer(), nullable=True),
        sa.Column('current_step', sa.String(), nullable=True),
        sa.Column('findings', sa.JSON(), nullable=True),
        sa.Column('tool_outputs', sa.JSON(), nullable=True),
        sa.Column('recon', sa.JSON(), nullable=True),
        sa.Column('ai_summary', sa.JSON(), nullable=True),
        sa.Column('logs', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('last_scan_at', sa.DateTime(), nullable=True),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.Column('parent_scan_id', sa.String(), nullable=True),
        sa.Column('user_id', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['parent_scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_scans_target_hash', 'scans', ['target_hash'], unique=False)

    op.create_table(
        'vulnerability_fingerprints',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('fingerprint', sa.String(length=64), nullable=True),
        sa.Column('first_seen_scan_id', sa.String(), nullable=True),
        sa.Column('last_seen_scan_id', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['first_seen_scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['last_seen_scan_id'], ['scans.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_vulnerability_fingerprints_fingerprint', 'vulnerability_fingerprints', ['fingerprint'], unique=True)

    op.create_table(
        'llm_api_keys',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=True),
        sa.Column('api_key', sa.String(), nullable=False),
        sa.Column('model', sa.String(length=100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'preprocessed_datasets',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('rows', sa.Integer(), nullable=True),
        sa.Column('features', sa.Integer(), nullable=True),
        sa.Column('file_path', sa.String(length=512), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'trained_models',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('dataset_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('params', sa.JSON(), nullable=True),
        sa.Column('metrics', sa.JSON(), nullable=True),
        sa.Column('model_path', sa.String(length=512), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['dataset_id'], ['preprocessed_datasets.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('trained_models')
    op.drop_table('preprocessed_datasets')
    op.drop_table('llm_api_keys')
    op.drop_index('ix_vulnerability_fingerprints_fingerprint', table_name='vulnerability_fingerprints')
    op.drop_table('vulnerability_fingerprints')
    op.drop_index('ix_scans_target_hash', table_name='scans')
    op.drop_table('scans')
    op.drop_index('ix_users_email', table_name='users')
    op.drop_index('ix_users_username', table_name='users')
    op.drop_table('users')
