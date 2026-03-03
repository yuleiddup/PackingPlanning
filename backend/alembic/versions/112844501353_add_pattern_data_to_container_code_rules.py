"""add_pattern_data_to_container_code_rules

Revision ID: 112844501353
Revises: ccc9a19d3721
Create Date: 2025-11-21 09:29:18.615210

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


# revision identifiers, used by Alembic.
revision = '112844501353'
down_revision = 'ccc9a19d3721'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add pattern_data column to container_code_rules table
    op.add_column('container_code_rules',
        sa.Column('pattern_data', mysql.JSON(), nullable=True))


def downgrade() -> None:
    # Remove pattern_data column from container_code_rules table
    op.drop_column('container_code_rules', 'pattern_data')