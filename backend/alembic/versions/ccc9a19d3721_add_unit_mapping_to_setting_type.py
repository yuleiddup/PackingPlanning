"""add_unit_mapping_to_setting_type

Revision ID: ccc9a19d3721
Revises: 7fd438cc0ffb
Create Date: 2025-11-18 13:55:22.936173

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ccc9a19d3721'
down_revision = '7fd438cc0ffb'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 使用原始SQL修改ENUM类型，添加 unit_mapping 枚举值
    op.execute("""
        ALTER TABLE settings
        MODIFY COLUMN setting_type ENUM(
            'container_sort_rule',
            'container_code_rule',
            'system_config',
            'packaging_method',
            'packaging_supplier',
            'unit',
            'chinese_unit',
            'unit_mapping'
        ) NOT NULL
    """)


def downgrade() -> None:
    # 回滚时移除 unit_mapping 枚举值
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