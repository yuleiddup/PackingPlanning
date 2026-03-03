""""add_packing_plan_config_to_setting_type_enum"

Revision ID: afab1416f244
Revises: a37f6fe3acdd
Create Date: 2025-12-17 11:18:32.034585

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'afab1416f244'
down_revision = 'a37f6fe3acdd'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add 'packing_plan_config' to the setting_type ENUM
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
            'unit_mapping',
            'factory',
            'packing_plan_config'
        ) NOT NULL
    """)


def downgrade() -> None:
    # Remove 'packing_plan_config' from the setting_type ENUM
    # First delete any records with this type
    op.execute("DELETE FROM settings WHERE setting_type = 'packing_plan_config'")

    # Then modify the column to remove the value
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
            'unit_mapping',
            'factory'
        ) NOT NULL
    """)
