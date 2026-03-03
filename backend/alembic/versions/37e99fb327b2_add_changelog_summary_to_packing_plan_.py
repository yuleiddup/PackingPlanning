"""add_changelog_summary_to_packing_plan_versions

Revision ID: 37e99fb327b2
Revises: dc01
Create Date: 2025-11-04 13:07:25.506654

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


# revision identifiers, used by Alembic.
revision = '37e99fb327b2'
down_revision = 'dc01'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加 changelog_summary 字段到 packing_plan_versions 表"""
    op.add_column('packing_plan_versions',
        sa.Column('changelog_summary', mysql.JSON(), nullable=True)
    )


def downgrade() -> None:
    """删除 changelog_summary 字段"""
    op.drop_column('packing_plan_versions', 'changelog_summary')