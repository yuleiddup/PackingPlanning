"""add draft_changes table

Revision ID: dc01
Revises: add_import_history_001
Create Date: 2025-01-04 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = 'dc01'
down_revision = 'a1b2c3d4e5f6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """创建 draft_changes 表用于记录草稿期间的变更"""

    op.create_table(
        'draft_changes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('change_type', sa.Enum(
            'MATERIAL_CREATED', 'MATERIAL_UPDATED', 'MATERIAL_DELETED',
            'ASSIGNMENT_CREATED', 'ASSIGNMENT_UPDATED', 'ASSIGNMENT_DELETED', 'ASSIGNMENT_MOVED',
            'CONTAINER_CREATED', 'CONTAINER_UPDATED', 'CONTAINER_DELETED',
            'BATCH_IMPORT',
            name='draftchangetype'
        ), nullable=False),
        sa.Column('entity_type', sa.String(length=50), nullable=True),
        sa.Column('entity_id', sa.Integer(), nullable=True),
        sa.Column('old_data', mysql.JSON(), nullable=True),
        sa.Column('new_data', mysql.JSON(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True),
        sa.Column('is_archived', sa.Integer(), server_default='0', nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['plan_id'], ['packing_plans.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # 创建索引优化查询性能
    op.create_index(op.f('ix_draft_changes_id'), 'draft_changes', ['id'], unique=False)
    op.create_index(op.f('ix_draft_changes_plan_id'), 'draft_changes', ['plan_id'], unique=False)
    op.create_index(op.f('ix_draft_changes_created_at'), 'draft_changes', ['created_at'], unique=False)
    op.create_index('idx_plan_created', 'draft_changes', ['plan_id', 'created_at'], unique=False)
    op.create_index('idx_plan_type', 'draft_changes', ['plan_id', 'change_type'], unique=False)


def downgrade() -> None:
    """删除 draft_changes 表"""

    op.drop_index('idx_plan_type', table_name='draft_changes')
    op.drop_index('idx_plan_created', table_name='draft_changes')
    op.drop_index(op.f('ix_draft_changes_created_at'), table_name='draft_changes')
    op.drop_index(op.f('ix_draft_changes_plan_id'), table_name='draft_changes')
    op.drop_index(op.f('ix_draft_changes_id'), table_name='draft_changes')
    op.drop_table('draft_changes')
