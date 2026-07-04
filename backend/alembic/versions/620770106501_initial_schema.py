"""initial_schema

Revision ID: 620770106501
Revises: 
Create Date: 2026-06-30 21:15:35.439971

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '620770106501'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'host_metrics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.Column('cpu_usage', sa.Float(), nullable=False),
        sa.Column('ram_used', sa.Float(), nullable=False),
        sa.Column('ram_total', sa.Float(), nullable=False),
        sa.Column('storage_used', sa.Float(), nullable=False),
        sa.Column('storage_total', sa.Float(), nullable=False),
        sa.Column('daemon_status', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'api_key_pool',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('model_name', sa.String(), nullable=False),
        sa.Column('api_key_masked', sa.String(), nullable=False),
        sa.Column('encrypted_secret', sa.String(), nullable=True),
        sa.Column('provider_type', sa.String(), nullable=True),
        sa.Column('tpm_limit', sa.Integer(), nullable=True),
        sa.Column('daily_budget', sa.Float(), nullable=True),
        sa.Column('predicted_exhaustion', sa.DateTime(), nullable=True),
        sa.Column('last_probe_status', sa.String(), nullable=True),
        sa.Column('assigned_agents', sa.String(), nullable=True),
        sa.Column('rpm_limit', sa.Integer(), nullable=False),
        sa.Column('current_usage_pct', sa.Float(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'model_usage',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key_id', sa.Integer(), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.Column('prompt_tokens', sa.Integer(), nullable=False),
        sa.Column('completion_tokens', sa.Integer(), nullable=False),
        sa.Column('total_tokens', sa.Integer(), nullable=False),
        sa.Column('cost_usd', sa.Float(), nullable=False),
        sa.Column('latency_ms', sa.Integer(), nullable=False),
        sa.Column('status_code', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.String(), nullable=True),
        sa.Column('agent_name', sa.String(), nullable=True),
        sa.Column('task_id', sa.String(), nullable=True),
        sa.Column('workflow_id', sa.String(), nullable=True),
        sa.Column('context_tag', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['key_id'], ['api_key_pool.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_model_usage_task', 'model_usage', ['task_id', 'timestamp'])
    op.create_index('ix_model_usage_session', 'model_usage', ['session_id', 'timestamp'])
    op.create_index('ix_model_usage_agent', 'model_usage', ['agent_name', 'timestamp'])

    op.create_table(
        'agent_runs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('profile_name', sa.String(), nullable=False),
        sa.Column('role', sa.String(), nullable=False),
        sa.Column('model_route', sa.String(), nullable=False),
        sa.Column('supervisor_id', sa.String(), nullable=True),
        sa.Column('backend_type', sa.String(), nullable=False),
        sa.Column('layer', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('start_time', sa.DateTime(), nullable=False),
        sa.Column('end_time', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'tasks',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('run_id', sa.String(), nullable=True),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('agent_name', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('parent_task_id', sa.String(), nullable=True),
        sa.Column('priority', sa.String(), nullable=False),
        sa.Column('error_count', sa.Integer(), nullable=False),
        sa.Column('loop_score', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['agent_runs.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'agent_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('run_id', sa.String(), nullable=True),
        sa.Column('task_id', sa.String(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('message', sa.String(), nullable=False),
        sa.Column('log_level', sa.String(), nullable=False),
        sa.Column('tool_name', sa.String(), nullable=True),
        sa.Column('mcp_resource', sa.String(), nullable=True),
        sa.Column('token_cost', sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(['run_id'], ['agent_runs.id']),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'user',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(), nullable=False),
        sa.Column('hashed_password', sa.String(), nullable=False),
        sa.Column('role', sa.String(), nullable=False),
        sa.Column('totp_secret', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_user_username', 'user', ['username'], unique=True)

    op.create_table(
        'warden_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(), nullable=False),
        sa.Column('severity', sa.String(), nullable=False),
        sa.Column('agent_ref', sa.String(), nullable=True),
        sa.Column('key_ref', sa.Integer(), nullable=True),
        sa.Column('reasoning', sa.String(), nullable=False),
        sa.Column('action_taken', sa.String(), nullable=False),
        sa.Column('approved_by', sa.String(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'audit_log',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('actor', sa.String(), nullable=False),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('target', sa.String(), nullable=False),
        sa.Column('ip', sa.String(), nullable=True),
        sa.Column('result', sa.String(), nullable=False),
        sa.Column('ts', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'agent_profiles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('agent_name', sa.String(), nullable=False),
        sa.Column('role', sa.String(), nullable=False),
        sa.Column('soul_md', sa.String(), nullable=False),
        sa.Column('taste_md', sa.String(), nullable=False),
        sa.Column('model_route', sa.String(), nullable=False),
        sa.Column('enabled_tools', sa.String(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('agent_name'),
    )

    op.create_table(
        'skills',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('source_tier', sa.String(), nullable=False),
        sa.Column('owner_agent', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=False),
        sa.Column('file_ref', sa.String(), nullable=False),
        sa.Column('usage_count', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'sessions_index',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.String(), nullable=False),
        sa.Column('agent_name', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('start_time', sa.DateTime(), nullable=False),
        sa.Column('end_time', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_id'),
    )

    op.create_table(
        'mcp_registry',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('resource', sa.String(), nullable=False),
        sa.Column('constraint', sa.String(), nullable=False),
        sa.Column('verdict', sa.String(), nullable=False),
        sa.Column('hit_count', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'tunnels',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('url', sa.String(), nullable=False),
        sa.Column('target', sa.String(), nullable=False),
        sa.Column('access_policy', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('token_ref', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'output_channels',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('platform', sa.String(), nullable=False),
        sa.Column('account', sa.String(), nullable=False),
        sa.Column('quota_used', sa.Integer(), nullable=False),
        sa.Column('quota_limit', sa.Integer(), nullable=False),
        sa.Column('next_run', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'agent_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('from_agent', sa.String(), nullable=False),
        sa.Column('to_agent', sa.String(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=True),
        sa.Column('content', sa.String(), nullable=False),
        sa.Column('ts', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'pairing_requests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('platform', sa.String(), nullable=False),
        sa.Column('username', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('requested_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
    )


def downgrade() -> None:
    op.drop_table('pairing_requests')
    op.drop_table('agent_messages')
    op.drop_table('output_channels')
    op.drop_table('tunnels')
    op.drop_table('mcp_registry')
    op.drop_table('sessions_index')
    op.drop_table('skills')
    op.drop_table('agent_profiles')
    op.drop_table('audit_log')
    op.drop_table('warden_events')
    op.drop_index('ix_user_username', table_name='user')
    op.drop_table('user')
    op.drop_table('agent_logs')
    op.drop_table('tasks')
    op.drop_table('agent_runs')
    op.drop_index('ix_model_usage_agent', table_name='model_usage')
    op.drop_index('ix_model_usage_session', table_name='model_usage')
    op.drop_index('ix_model_usage_task', table_name='model_usage')
    op.drop_table('model_usage')
    op.drop_table('api_key_pool')
    op.drop_table('host_metrics')
