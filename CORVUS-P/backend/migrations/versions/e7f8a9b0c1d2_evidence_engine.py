"""Evidence engine tables and users.role

Revision ID: e7f8a9b0c1d2
Revises: d5a1b2c3e4f6
Create Date: 2026-12-31 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'e7f8a9b0c1d2'
down_revision: Union[str, None] = 'd5a1b2c3e4f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('role', sa.String(length=32), nullable=False, server_default='analyst'))

    op.create_table(
        'evidence_collection_runs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('target', sa.String(length=512), nullable=True),
        sa.Column('policy', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('collector', sa.String(length=120), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True),
        sa.Column('network_requests', sa.Integer(), nullable=False),
        sa.Column('summary', sa.JSON(), nullable=True),
        sa.Column('error', sa.String(length=1024), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_evidence_collection_runs_scan_id', 'evidence_collection_runs', ['scan_id'])

    op.create_table(
        'evidence_records',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('finding_id', sa.String(length=128), nullable=False),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('run_id', sa.String(), nullable=True),
        sa.Column('source_tool', sa.String(length=80), nullable=True),
        sa.Column('source_type', sa.String(length=64), nullable=False),
        sa.Column('evidence_type', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=40), nullable=False),
        sa.Column('raw_path', sa.String(length=1024), nullable=True),
        sa.Column('raw_sha256', sa.String(length=64), nullable=True),
        sa.Column('raw_size', sa.Integer(), nullable=True),
        sa.Column('normalized', sa.JSON(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('provenance', sa.JSON(), nullable=True),
        sa.Column('captured_at', sa.DateTime(), nullable=True),
        sa.Column('collected_at', sa.DateTime(), nullable=True),
        sa.Column('immutable', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['run_id'], ['evidence_collection_runs.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    for name, cols in (
        ('ix_evidence_records_finding_id', ['finding_id']),
        ('ix_evidence_records_scan_id', ['scan_id']),
        ('ix_evidence_records_run_id', ['run_id']),
        ('ix_evidence_records_raw_sha256', ['raw_sha256']),
    ):
        op.create_index(name, 'evidence_records', cols)

    op.create_table(
        'evidence_metadata',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('evidence_id', sa.String(), nullable=False),
        sa.Column('key', sa.String(length=128), nullable=False),
        sa.Column('value', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['evidence_id'], ['evidence_records.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_evidence_metadata_evidence_id', 'evidence_metadata', ['evidence_id'])

    op.create_table(
        'evidence_relationships',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('evidence_id', sa.String(), nullable=False),
        sa.Column('related_type', sa.String(length=64), nullable=False),
        sa.Column('related_id', sa.String(length=256), nullable=False),
        sa.Column('relation', sa.String(length=64), nullable=False),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['evidence_id'], ['evidence_records.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_evidence_relationships_evidence_id', 'evidence_relationships', ['evidence_id'])
    op.create_index('ix_evidence_relationships_related_id', 'evidence_relationships', ['related_id'])

    op.create_table(
        'evidence_completeness_results',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('finding_id', sa.String(length=128), nullable=False),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('run_id', sa.String(), nullable=True),
        sa.Column('category', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=40), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('required', sa.JSON(), nullable=True),
        sa.Column('present', sa.JSON(), nullable=True),
        sa.Column('missing', sa.JSON(), nullable=True),
        sa.Column('notes', sa.JSON(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('assessed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['run_id'], ['evidence_collection_runs.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    for name, cols in (
        ('ix_evidence_completeness_results_finding_id', ['finding_id']),
        ('ix_evidence_completeness_results_scan_id', ['scan_id']),
        ('ix_evidence_completeness_results_run_id', ['run_id']),
    ):
        op.create_index(name, 'evidence_completeness_results', cols)

    op.create_table(
        'reviewer_assignments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('finding_id', sa.String(length=128), nullable=False),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('reviewer_id', sa.String(), nullable=False),
        sa.Column('reviewer_role', sa.String(length=32), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('assigned_by', sa.String(), nullable=True),
        sa.Column('assigned_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['reviewer_id'], ['users.id']),
        sa.ForeignKeyConstraint(['assigned_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_reviewer_assignments_finding_id', 'reviewer_assignments', ['finding_id'])
    op.create_index('ix_reviewer_assignments_scan_id', 'reviewer_assignments', ['scan_id'])
    op.create_index('ix_reviewer_assignments_reviewer_id', 'reviewer_assignments', ['reviewer_id'])

    op.create_table(
        'reviewer_decisions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('assignment_id', sa.String(), nullable=True),
        sa.Column('finding_id', sa.String(length=128), nullable=False),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('reviewer_id', sa.String(), nullable=False),
        sa.Column('reviewer_role', sa.String(length=32), nullable=False),
        sa.Column('decision', sa.String(length=32), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('rationale', sa.String(length=4000), nullable=True),
        sa.Column('evidence_refs', sa.JSON(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('superseded_by', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['assignment_id'], ['reviewer_assignments.id']),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['reviewer_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    for name, cols in (
        ('ix_reviewer_decisions_finding_id', ['finding_id']),
        ('ix_reviewer_decisions_scan_id', ['scan_id']),
        ('ix_reviewer_decisions_reviewer_id', ['reviewer_id']),
        ('ix_reviewer_decisions_assignment_id', ['assignment_id']),
    ):
        op.create_index(name, 'reviewer_decisions', cols)

    op.create_table(
        'adjudication_records',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('finding_id', sa.String(length=128), nullable=False),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('adjudicator_id', sa.String(), nullable=False),
        sa.Column('final_label', sa.String(length=32), nullable=False),
        sa.Column('rationale', sa.String(length=4000), nullable=True),
        sa.Column('reviewer_a_decision_id', sa.String(), nullable=True),
        sa.Column('reviewer_b_decision_id', sa.String(), nullable=True),
        sa.Column('disagreement', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['adjudicator_id'], ['users.id']),
        sa.ForeignKeyConstraint(['reviewer_a_decision_id'], ['reviewer_decisions.id']),
        sa.ForeignKeyConstraint(['reviewer_b_decision_id'], ['reviewer_decisions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_adjudication_records_finding_id', 'adjudication_records', ['finding_id'])
    op.create_index('ix_adjudication_records_scan_id', 'adjudication_records', ['scan_id'])

    op.create_table(
        'evidence_audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('evidence_id', sa.String(), nullable=True),
        sa.Column('finding_id', sa.String(length=128), nullable=True),
        sa.Column('scan_id', sa.String(), nullable=True),
        sa.Column('actor_id', sa.String(), nullable=True),
        sa.Column('action', sa.String(length=64), nullable=False),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['evidence_id'], ['evidence_records.id']),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id']),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    for name, cols in (
        ('ix_evidence_audit_logs_evidence_id', ['evidence_id']),
        ('ix_evidence_audit_logs_finding_id', ['finding_id']),
        ('ix_evidence_audit_logs_scan_id', ['scan_id']),
    ):
        op.create_index(name, 'evidence_audit_logs', cols)


def downgrade() -> None:
    op.drop_table('evidence_audit_logs')
    op.drop_table('adjudication_records')
    op.drop_table('reviewer_decisions')
    op.drop_table('reviewer_assignments')
    op.drop_table('evidence_completeness_results')
    op.drop_table('evidence_relationships')
    op.drop_table('evidence_metadata')
    op.drop_table('evidence_records')
    op.drop_table('evidence_collection_runs')
    op.drop_column('users', 'role')
