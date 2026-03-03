"""add_packaging_setting_types

Revision ID: 854ec4419d69
Revises: 80982489bc10
Create Date: 2025-07-30 21:57:22.879064

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '854ec4419d69'
down_revision = '80982489bc10'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 添加新的枚举值到setting_type列
    op.execute("ALTER TABLE settings MODIFY COLUMN setting_type ENUM('container_sort_rule', 'container_code_rule', 'system_config', 'packaging_method', 'packaging_supplier')")
    
    # 插入包装方式配置
    op.execute("""
        INSERT INTO settings (`key`, value, description, setting_type, is_active) VALUES 
        ('packaging_method_options', '["木箱", "铁木箱", "盖板", "纸箱", "裸装"]', '包装方式选项配置', 'packaging_method', 1)
    """)
    
    # 插入包装供方配置  
    op.execute("""
        INSERT INTO settings (`key`, value, description, setting_type, is_active) VALUES 
        ('packaging_supplier_options', '["封闭装箱", "厂内装箱"]', '包装供方选项配置', 'packaging_supplier', 1)
    """)


def downgrade() -> None:
    # 删除插入的设置
    op.execute("DELETE FROM settings WHERE `key` IN ('packaging_method_options', 'packaging_supplier_options')")
    
    # 恢复原来的枚举值
    op.execute("ALTER TABLE settings MODIFY COLUMN setting_type ENUM('container_sort_rule', 'container_code_rule', 'system_config')")