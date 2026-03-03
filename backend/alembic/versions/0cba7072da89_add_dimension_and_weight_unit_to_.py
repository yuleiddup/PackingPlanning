"""add_dimension_and_weight_unit_to_containers

Revision ID: 0cba7072da89
Revises: ec735dfb7a0f
Create Date: 2025-11-12 14:36:47.656198

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0cba7072da89'
down_revision = 'ec735dfb7a0f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 添加尺寸单位字段，默认值为'mm'
    op.add_column('containers', sa.Column('dimension_unit', sa.String(10), server_default='mm', nullable=True))

    # 添加重量单位字段，默认值为'kg'
    op.add_column('containers', sa.Column('weight_unit', sa.String(10), server_default='kg', nullable=True))


def downgrade() -> None:
    # 删除添加的字段
    op.drop_column('containers', 'weight_unit')
    op.drop_column('containers', 'dimension_unit')