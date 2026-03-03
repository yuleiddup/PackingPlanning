"""add_freeze_container_codes_to_packing_plans

Revision ID: 9f070663c143
Revises: afab1416f244
Create Date: 2025-12-18 10:04:08.045980

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '9f070663c143'
down_revision = 'afab1416f244'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add freeze_container_codes column to packing_plans table
    op.add_column('packing_plans', sa.Column(
        'freeze_container_codes',
        sa.Boolean(),
        nullable=True,
        comment='Container code freeze setting (null=inherit global, true=frozen, false=not frozen)'
    ))


def downgrade() -> None:
    # Remove freeze_container_codes column from packing_plans table
    op.drop_column('packing_plans', 'freeze_container_codes')
