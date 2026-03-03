"""add archived_at_version to draft_changes

Revision ID: dc02
Revises: merge_heads_001
Create Date: 2025-12-11 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'dc02'
down_revision = 'merge_heads_001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加 archived_at_version 字段到 draft_changes 表，用于区分不同版本的变更"""
    op.add_column('draft_changes', sa.Column('archived_at_version', sa.String(length=20), nullable=True, comment='归档时的版本号'))

    # 创建索引优化按版本查询的性能
    op.create_index('idx_plan_version', 'draft_changes', ['plan_id', 'archived_at_version'], unique=False)


def downgrade() -> None:
    """删除 archived_at_version 字段"""
    op.drop_index('idx_plan_version', table_name='draft_changes')
    op.drop_column('draft_changes', 'archived_at_version')
