"""add_unit_and_chinese_unit_to_setting_type

Revision ID: 7fd438cc0ffb
Revises: d22e357e909c
Create Date: 2025-11-18 13:48:27.034205

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7fd438cc0ffb'
down_revision = 'd22e357e909c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 使用原始SQL修改ENUM类型，添加新的枚举值
    op.execute("""
        ALTER TABLE settings
        MODIFY COLUMN setting_type ENUM(
            'container_sort_rule',
            'container_code_rule',
            'system_config',
            'packaging_method',
            'packaging_supplier',
            'unit',
            'chinese_unit'
        ) NOT NULL
    """)


def downgrade() -> None:
    # 回滚时移除新增的枚举值
    op.execute("""
        ALTER TABLE settings
        MODIFY COLUMN setting_type ENUM(
            'container_sort_rule',
            'container_code_rule',
            'system_config',
            'packaging_method',
            'packaging_supplier'
        ) NOT NULL
    """)