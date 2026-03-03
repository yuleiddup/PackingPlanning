"""Merge migration heads

Revision ID: 58de00a19d32
Revises: 6e9c0ae14055, box_code_rules_init, fix_container_unique_constraint
Create Date: 2025-07-27 07:40:50.302749

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '58de00a19d32'
down_revision = ('6e9c0ae14055', 'box_code_rules_init', 'fix_container_unique_constraint')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass